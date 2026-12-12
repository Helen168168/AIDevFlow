import asyncio
import time

from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from backend.app.agent.code_review.prompts import SYSTEM_PROMPT, build_review_prompt
from backend.app.agent.code_review.state import (
    AgentExecutionError,
    AgentResult,
    CodeReviewState,
    ModelUsage,
    quality_gate_reasons,
)
from backend.app.agent.code_review.tools import ProjectRuleSearch, get_pull_request_diff
from backend.app.code_review.model import CodeReviewTask
from backend.app.code_review.schema.task import (
    CodeReviewReport,
    ReviewedCodeReviewFile,
    SkippedCodeReviewFile,
    UnreviewedCodeReviewFile,
)
from backend.app.code_review.service.diff_service import DiffBatch, diff_preparation_service
from backend.core.conf import settings


async def acquire_changes(state: CodeReviewState) -> dict[str, object]:
    """Acquire the PR diff from the persisted code-review task."""
    return {'pull_request_diff': get_pull_request_diff(state['task'])}


async def analyze_changes(state: CodeReviewState) -> dict[str, object]:
    """Classify and batch changed code while preserving diff line numbers."""
    prepared = diff_preparation_service.prepare(
        state['pull_request_diff'],
        max_tokens=settings.CODE_REVIEW_DIFF_BATCH_MAX_TOKENS,
        model=settings.CODE_REVIEW_MODEL,
    )
    executions = [
        {
            'batch_number': index,
            'side': batch.side,
            'files': list(batch.line_ranges),
            'estimated_input_tokens': batch.input_tokens + settings.CODE_REVIEW_BATCH_REQUEST_OVERHEAD_TOKENS,
            'status': 'not_started',
            'duration_ms': None,
            'error': None,
        }
        for index, batch in enumerate(prepared.batches, start=1)
    ]
    if state.get('batch_progress') is not None:
        await state['batch_progress'](executions)
    return {'prepared_diff': prepared, 'batch_executions': executions}


async def review_changes(state: CodeReviewState) -> dict[str, object]:
    """Review each prepared batch and load project rules only through model tool calls."""
    task = state['task']
    prepared = state['prepared_diff']
    executions = state['batch_executions']
    skipped = [SkippedCodeReviewFile(path=item.path, reason=item.reason) for item in prepared.skipped_files]
    unreviewed = [UnreviewedCodeReviewFile(path=item.path, reason=item.reason) for item in prepared.unreviewed_files]

    if settings.CODE_REVIEW_AGENT_MODE == 'mock':
        for execution in executions:
            execution['status'] = 'completed'
            execution['duration_ms'] = 0
        if state.get('batch_progress') is not None:
            await state['batch_progress'](executions)
        report = CodeReviewReport(
            commit_sha=task.commit_sha,
            reviewed_files=[
                ReviewedCodeReviewFile(path=path)
                for path in dict.fromkeys(path for batch in prepared.batches for path in batch.paths)
            ],
            skipped_files=skipped,
            unreviewed_files=unreviewed,
        )
        return {
            'report': report,
            'model_calls': [ModelUsage(model='mock', duration_ms=0, input_tokens=0, output_tokens=0)],
            'tool_calls': [],
            'batch_executions': executions,
        }

    suggestions = []
    tool_calls: list[dict[str, object]] = []
    model_calls: list[ModelUsage] = []
    reviewed_paths: list[str] = []
    consumed_tokens = 0
    for batch_number, batch in enumerate(prepared.batches, start=1):
        execution = executions[batch_number - 1]
        request_tokens = batch.input_tokens + settings.CODE_REVIEW_BATCH_REQUEST_OVERHEAD_TOKENS
        if consumed_tokens + request_tokens > settings.CODE_REVIEW_TASK_MAX_INPUT_TOKENS:
            execution['error'] = 'Task input token budget exhausted'
            unreviewed.extend(UnreviewedCodeReviewFile(path=path, reason=str(execution['error'])) for path in batch.paths)
            await _publish_progress(state, executions)
            continue
        consumed_tokens += request_tokens
        execution['status'] = 'running'
        execution['error'] = None
        await _publish_progress(state, executions)
        started = time.perf_counter()
        try:
            batch_result = await _review_batch(
                task,
                batch,
                batch_number=batch_number,
                batch_count=len(prepared.batches),
            )
        except AgentExecutionError as exc:
            execution['status'] = 'failed'
            execution['duration_ms'] = round((time.perf_counter() - started) * 1000)
            execution['error'] = str(exc)
            model_calls.append(exc.model_usage)
            tool_calls.extend(exc.tool_calls)
            unreviewed.extend(
                UnreviewedCodeReviewFile(path=path, reason=f'Batch execution failed: {exc}') for path in batch.paths
            )
            await _publish_progress(state, executions)
            continue
        execution['status'] = 'completed'
        execution['duration_ms'] = round((time.perf_counter() - started) * 1000)
        suggestions.extend(batch_result.report.suggestions)
        tool_calls.extend(batch_result.tool_calls)
        model_calls.extend(batch_result.model_calls)
        reviewed_paths.extend(batch.paths)
        await _publish_progress(state, executions)

    report = CodeReviewReport(
        commit_sha=task.commit_sha,
        suggestions=list({(item.code_location, item.problem_and_impact): item for item in suggestions}.values()),
        reviewed_files=[ReviewedCodeReviewFile(path=path) for path in dict.fromkeys(reviewed_paths)],
        skipped_files=skipped,
        unreviewed_files=list({(item.path, item.reason): item for item in unreviewed}.values()),
    )
    return {
        'report': report,
        'tool_calls': tool_calls,
        'model_calls': model_calls,
        'batch_executions': executions,
    }


async def validate_report(state: CodeReviewState) -> dict[str, object]:
    """Validate commit, changed locations, and cited rule provenance."""
    validate_review_result(state)
    return {}


def validate_review_result(state: CodeReviewState) -> None:
    """Validate a report without requiring a graph invocation."""
    task, report = state['task'], state['report']
    if report.commit_sha != task.commit_sha:
        raise ValueError('审查报告 commit_sha 与任务不一致')
    matched_paths = {
        str(path)
        for call in state.get('tool_calls', [])
        for path in call.get('matched_paths', [])
        if isinstance(path, str)
    }
    for suggestion in report.suggestions:
        file_path = suggestion.code_location.split(':', maxsplit=1)[0]
        if f'diff --git a/{file_path} b/{file_path}' not in task.diff:
            raise ValueError(f'审查建议位置不属于本次差异: {suggestion.code_location}')
        cited_paths = [
            token.strip('`,.;()[]').split(':', maxsplit=1)[0]
            for token in suggestion.evidence.split()
            if 'docs/' in token
        ]
        if any(path not in matched_paths for path in cited_paths):
            raise ValueError('审查建议引用了工具未实际检索到的规范路径')


async def evaluate_quality_gate(state: CodeReviewState) -> dict[str, object]:
    """Make the deterministic quality-gate decision inside the workflow."""
    reasons = quality_gate_reasons(state['report'])
    return {'blocking_reasons': reasons, 'build_allowed': not reasons}


async def _publish_progress(state: CodeReviewState, executions: list[dict[str, object]]) -> None:
    callback = state.get('batch_progress')
    if callback is not None:
        await callback(executions)


async def _review_batch(
    task: CodeReviewTask,
    batch: DiffBatch,
    *,
    batch_number: int,
    batch_count: int,
) -> AgentResult:
    search = ProjectRuleSearch()

    @tool
    def search_project_rules(query: str) -> str:
        """Search configured development and architecture standards for relevant evidence."""
        return search.search(query)

    model = ChatOpenAI(
        model=settings.CODE_REVIEW_MODEL,
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL,
    )
    agent = create_agent(
        model=model,
        tools=[search_project_rules],
        system_prompt=SYSTEM_PROMPT,
        response_format=CodeReviewReport,
    )
    prompt = build_review_prompt(
        task,
        batch.content,
        side=batch.side,
        batch_number=batch_number,
        batch_count=batch_count,
    )
    started = time.perf_counter()
    try:
        async with asyncio.timeout(settings.CODE_REVIEW_MODEL_TIMEOUT_SECONDS):
            result = await agent.ainvoke({'messages': [{'role': 'user', 'content': prompt}]})
    except Exception as exc:
        duration_ms = round((time.perf_counter() - started) * 1000)
        error = (
            f'Model call timed out after {settings.CODE_REVIEW_MODEL_TIMEOUT_SECONDS} seconds'
            if isinstance(exc, TimeoutError)
            else str(exc)
        )
        raise AgentExecutionError(
            error,
            model_usage=ModelUsage(settings.CODE_REVIEW_MODEL, duration_ms, succeeded=False, error=error),
            tool_calls=search.calls,
        ) from exc

    duration_ms = round((time.perf_counter() - started) * 1000)
    input_tokens = output_tokens = cache_read_tokens = cache_write_tokens = 0
    usage_known = False
    for message in result.get('messages', []):
        usage = getattr(message, 'usage_metadata', None) or {}
        if usage:
            usage_known = True
            input_tokens += usage.get('input_tokens', 0)
            output_tokens += usage.get('output_tokens', 0)
            details = usage.get('input_token_details', {})
            cache_read_tokens += details.get('cache_read', 0)
            cache_write_tokens += details.get('cache_creation', 0)
    return AgentResult(
        report=CodeReviewReport.model_validate(result['structured_response']),
        tool_calls=search.calls,
        model_calls=[
            ModelUsage(
                model=settings.CODE_REVIEW_MODEL,
                duration_ms=duration_ms,
                input_tokens=input_tokens if usage_known else None,
                output_tokens=output_tokens if usage_known else None,
                cache_read_tokens=cache_read_tokens if usage_known else None,
                cache_write_tokens=cache_write_tokens if usage_known else None,
            )
        ],
    )
