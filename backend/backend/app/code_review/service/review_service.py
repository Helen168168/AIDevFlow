import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.code_review.schema.task import (
    CodeReviewCiResult,
    CreateCodeReviewTaskParam,
    CreateCodeReviewTaskResult,
)
from backend.app.code_review.service.agent_service import AgentExecutionError, ModelUsage, code_review_agent_service
from backend.app.code_review.service.execution_service import code_review_execution_service
from backend.app.code_review.service.github_service import github_data_service
from backend.app.code_review.service.task_service import code_review_task_service
from backend.common.log import log
from backend.core.conf import settings
from backend.database.db import async_db_session


class CodeReviewService:
    """Single business entry point shared by HTTP, Celery, and CI callers."""

    @staticmethod
    async def create(*, db: AsyncSession, obj: CreateCodeReviewTaskParam) -> CreateCodeReviewTaskResult:
        return await code_review_task_service.create(db=db, obj=obj)

    async def review_pull_request(
        self,
        *,
        repository: str,
        pull_request_number: int,
        commit_sha: str,
        github_token: str,
    ) -> CodeReviewCiResult:
        log.info(
            f'[github_data] collecting review input repository={repository} '
            f'pull_request={pull_request_number} commit_sha={commit_sha}',
        )
        task_param = await github_data_service.collect(
            repository=repository,
            pull_request_number=pull_request_number,
            commit_sha=commit_sha,
            token=github_token,
        )
        async with async_db_session.begin() as db:
            created = await self.create(db=db, obj=task_param)
        return await self.execute(created.task_id)

    async def execute(self, task_id: str) -> CodeReviewCiResult:
        """Claim, execute, and persist one review without depending on a transport."""
        async with async_db_session.begin() as db:
            claimed = await code_review_execution_service.claim(db, task_id)
        if claimed is None:
            async with async_db_session() as db:
                existing = await code_review_task_service.get_ci_result(db=db, task_id=task_id)
            if existing is None:
                raise RuntimeError(f'Code review task does not exist: {task_id}')
            log.info(f'[agent_execution] task={task_id} was already claimed or completed status={existing.status}')
            return existing

        task, attempt = claimed
        agent_input = code_review_agent_service.build_input(
            CreateCodeReviewTaskParam(
                repository=task.repository,
                pull_request_number=task.pull_request_number,
                commit_sha=task.commit_sha,
                commit_message=task.commit_message,
                diff=task.diff,
                ci_results=task.ci_results,
            ),
        )

        async def save_batch_progress(batch_executions: list[dict[str, object]]) -> None:
            async with async_db_session.begin() as db:
                await code_review_execution_service.save_batch_executions(db, attempt.id, batch_executions)

        try:
            async with asyncio.timeout(settings.CODE_REVIEW_TASK_TIMEOUT_SECONDS):
                result = await code_review_agent_service.run(agent_input, batch_progress=save_batch_progress)
            try:
                code_review_agent_service.validate(agent_input, result)
            except ValueError as exc:
                usage = result.model_calls[-1] if result.model_calls else ModelUsage(settings.CODE_REVIEW_MODEL, 0)
                raise AgentExecutionError(str(exc), model_usage=usage, tool_calls=result.tool_calls) from exc
            async with async_db_session.begin() as db:
                await code_review_execution_service.succeed(db, task, attempt, result)
        except Exception as exc:
            reason = (
                f'Code review execution timed out after {settings.CODE_REVIEW_TASK_TIMEOUT_SECONDS} seconds'
                if isinstance(exc, TimeoutError)
                else f'{type(exc).__name__}: {exc!s}'
            )
            await self._record_failure(task_id, reason, exc)
            log.exception(f'[agent_execution] task={task_id} failed: {reason}')
            return CodeReviewCiResult(
                task_id=task_id,
                status='failed',
                build_allowed=False,
                blocking_reasons=[reason],
                failure_reason=reason,
            )

        log.info(
            f'[quality_gate] task={task_id} build_allowed={result.build_allowed} '
            f'blocking_reason_count={len(result.blocking_reasons)}',
        )
        return CodeReviewCiResult(
            task_id=task_id,
            status='succeeded',
            build_allowed=result.build_allowed,
            blocking_reasons=result.blocking_reasons,
            report=result.report,
        )

    @staticmethod
    async def _record_failure(task_id: str, reason: str, exc: BaseException) -> None:
        usage = getattr(exc, 'model_usage', None)
        if usage is not None and not isinstance(usage, ModelUsage):
            usage = None
        tool_calls = getattr(exc, 'tool_calls', [])
        async with async_db_session.begin() as db:
            await code_review_execution_service.fail(
                db,
                task_id,
                reason,
                tool_calls=tool_calls,
                usage=usage,
            )


code_review_service = CodeReviewService()
