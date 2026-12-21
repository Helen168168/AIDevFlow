import time

from collections.abc import Awaitable, Callable

from backend.app.code_review.schema.execution import CodeReviewInput
from backend.app.code_review.schema.task import (
    CodeReviewReport,
    CodeReviewSuggestion,
    ReviewedCodeReviewFile,
    SkippedCodeReviewFile,
    UnreviewedCodeReviewFile,
)
from backend.app.code_review.service.diff_service import PreparedDiff
from backend.app.code_review.validator.report_validator import validate_report
from backend.core.conf import settings

BatchProgressCallback = Callable[[list[dict[str, object]]], Awaitable[None]]


class ReviewSession:
    """Deterministic task state exposed to one Deep Agent through narrow tools."""

    MAX_REJECTED_SUBMISSIONS_PER_BATCH = 2

    def __init__(
        self,
        task: CodeReviewInput,
        prepared: PreparedDiff,
        request_tokens: list[int],
        *,
        rule_path: str,
        rule_content: str,
        dimension: str | None = None,
        batch_progress: BatchProgressCallback | None = None,
    ) -> None:
        self.task = task
        self.prepared = prepared
        self.request_tokens = request_tokens
        self.rule_path = rule_path
        self.rule_content = rule_content
        self.dimension = dimension
        self.batch_progress = batch_progress
        self.executions = self._build_executions()
        self.suggestions: list[CodeReviewSuggestion] = []
        self.completed_batches: set[int] = set()
        self.unreviewed: list[UnreviewedCodeReviewFile] = [
            UnreviewedCodeReviewFile(path=item.path, reason=item.reason, line_ranges=list(item.line_ranges))
            for item in prepared.unreviewed_files
        ]
        self.consumed_tokens = 0
        self._started: dict[int, float] = {}
        self._rejected_submissions: dict[int, int] = {}

    def _build_executions(self) -> list[dict[str, object]]:
        return [
            {
                'batch_number': index,
                'dimension': self.dimension,
                'side': batch.side,
                'files': list(batch.line_ranges),
                'estimated_input_tokens': self.request_tokens[index - 1],
                'status': 'not_started',
                'duration_ms': None,
                'error': None,
            }
            for index, batch in enumerate(self.prepared.batches, start=1)
        ]

    async def publish_initial_state(self) -> None:
        await self._publish()

    async def get_review_batch(self, batch_number: int) -> dict[str, object]:
        """Return one prepared batch after enforcing task budget and execution order."""
        index = self._index(batch_number)
        execution = self.executions[index]
        # Reading a previously started batch is side-effect free. Agent runtimes
        # may repeat tool calls while continuing a model turn, including after a
        # submission has completed.
        if execution['status'] in {'running', 'completed'}:
            return self._batch_payload(batch_number, index)
        if execution['status'] in {'failed', 'skipped'}:
            return {'batch_number': batch_number, 'available': False, 'reason': execution['error']}
        if any(item['status'] == 'running' for item in self.executions):
            raise ValueError('Finish the running batch before requesting another batch')
        estimate = self.request_tokens[index]
        if self.consumed_tokens + estimate > settings.CODE_REVIEW_TASK_MAX_INPUT_TOKENS:
            await self._mark_unreviewed(index, 'Task input token budget exhausted', status='skipped')
            return {'batch_number': batch_number, 'available': False, 'reason': execution['error']}
        execution['status'] = 'running'
        self._started[batch_number] = time.perf_counter()
        await self._publish()
        return self._batch_payload(batch_number, index)

    def _batch_payload(self, batch_number: int, index: int) -> dict[str, object]:
        batch = self.prepared.batches[index]
        return {
            'batch_number': batch_number,
            'batch_count': len(self.prepared.batches),
            'side': batch.side,
            'commit_sha': self.task.commit_sha,
            'rule': {'path': self.rule_path, 'content': self.rule_content},
            'line_ranges': list(batch.line_ranges),
            'diff': batch.content,
        }

    async def submit_batch_review(
        self,
        batch_number: int,
        suggestions: list[dict[str, object]],
    ) -> dict[str, object]:
        """Validate and commit findings for the currently running batch."""
        index = self._index(batch_number)
        execution = self.executions[index]
        if execution['status'] != 'running':
            raise ValueError(f'Batch {batch_number} is not running')
        parsed = [
            CodeReviewSuggestion.model_validate({**item, 'dimension': self.dimension})
            for item in suggestions
        ]
        batch = self.prepared.batches[index]
        partial = CodeReviewReport(
            commit_sha=self.task.commit_sha,
            suggestions=parsed,
            reviewed_files=[
                ReviewedCodeReviewFile(path=path, line_ranges=[r for r in batch.line_ranges if r['path'] == path])
                for path in batch.paths
            ],
        )
        try:
            validate_report(self.task, type('_Result', (), {'report': partial})(), loaded_rule_paths={self.rule_path})
        except ValueError as exc:
            rejected_count = self._rejected_submissions.get(batch_number, 0) + 1
            self._rejected_submissions[batch_number] = rejected_count
            if rejected_count >= self.MAX_REJECTED_SUBMISSIONS_PER_BATCH:
                reason = (
                    f'Batch review validation failed after {rejected_count} submissions: {exc}'
                )
                self.consumed_tokens += self.request_tokens[index]
                await self._mark_unreviewed(index, reason, status='failed')
                return {
                    'accepted': True,
                    'batch_number': batch_number,
                    'finding_count': 0,
                    'completed_as': 'unreviewed',
                    'error': reason,
                }
            # Give the model one bounded correction attempt. Without a limit the
            # agent can repeat an invalid tool call until the global task timeout.
            return {
                'accepted': False,
                'batch_number': batch_number,
                'error': str(exc),
                'allowed_line_ranges': list(batch.line_ranges),
                'remaining_attempts': self.MAX_REJECTED_SUBMISSIONS_PER_BATCH - rejected_count,
            }
        self.suggestions.extend(parsed)
        self.completed_batches.add(batch_number)
        self.consumed_tokens += self.request_tokens[index]
        execution['status'] = 'completed'
        execution['duration_ms'] = self._duration(batch_number)
        await self._publish()
        return {'accepted': True, 'batch_number': batch_number, 'finding_count': len(parsed)}

    async def mark_batch_unreviewed(self, batch_number: int, reason: str) -> dict[str, object]:
        """Isolate a batch that cannot be reviewed and continue the task."""
        index = self._index(batch_number)
        if self.executions[index]['status'] != 'running':
            raise ValueError(f'Batch {batch_number} is not running')
        self.consumed_tokens += self.request_tokens[index]
        await self._mark_unreviewed(index, reason, status='failed')
        return {'accepted': True, 'batch_number': batch_number}

    async def finalize_pending(self) -> None:
        for index, execution in enumerate(self.executions):
            if execution['status'] in {'not_started', 'running'}:
                await self._mark_unreviewed(index, 'Agent did not complete this batch', status='failed')

    def build_report(self) -> CodeReviewReport:
        incomplete_paths = {item.path for item in self.unreviewed}
        reviewed = []
        for path in dict.fromkeys(path for batch in self.prepared.batches for path in batch.paths):
            planned = {i for i, batch in enumerate(self.prepared.batches, start=1) if path in batch.paths}
            if planned and planned <= self.completed_batches and path not in incomplete_paths:
                reviewed.append(
                    ReviewedCodeReviewFile(
                        path=path,
                        line_ranges=[
                            r for batch in self.prepared.batches for r in batch.line_ranges if r['path'] == path
                        ],
                    )
                )
        return CodeReviewReport(
            commit_sha=self.task.commit_sha,
            suggestions=list(
                {(item.code_location, item.problem_and_impact): item for item in self.suggestions}.values()
            ),
            reviewed_files=reviewed,
            skipped_files=[
                SkippedCodeReviewFile(path=item.path, reason=item.reason) for item in self.prepared.skipped_files
            ],
            unreviewed_files=list(
                {(item.path, item.reason, repr(item.line_ranges)): item for item in self.unreviewed}.values()
            ),
        )

    def _index(self, batch_number: int) -> int:
        if not 1 <= batch_number <= len(self.prepared.batches):
            raise ValueError(f'Unknown batch number: {batch_number}')
        return batch_number - 1

    async def _mark_unreviewed(self, index: int, reason: str, *, status: str) -> None:
        batch = self.prepared.batches[index]
        execution = self.executions[index]
        execution['status'] = status
        execution['error'] = reason
        execution['duration_ms'] = self._duration(index + 1)
        self.unreviewed.extend(
            UnreviewedCodeReviewFile(
                path=path,
                reason=reason,
                line_ranges=[item for item in batch.line_ranges if item['path'] == path],
            )
            for path in batch.paths
        )
        await self._publish()

    def _duration(self, batch_number: int) -> int | None:
        started = self._started.get(batch_number)
        return round((time.perf_counter() - started) * 1000) if started is not None else None

    async def _publish(self) -> None:
        if self.batch_progress is not None:
            await self.batch_progress(self.executions)
