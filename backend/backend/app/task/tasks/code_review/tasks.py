import asyncio

from celery.exceptions import SoftTimeLimitExceeded

from backend.app.code_review.service.agent_service import AgentExecutionError, ModelUsage, code_review_agent_service
from backend.app.code_review.service.execution_service import code_review_execution_service
from backend.app.task.celery import celery_app
from backend.common.log import log
from backend.core.conf import settings
from backend.database.db import async_db_session


@celery_app.task(
    name='code_review.execute',
    soft_time_limit=settings.CODE_REVIEW_TASK_TIMEOUT_SECONDS,
    time_limit=settings.CODE_REVIEW_TASK_TIMEOUT_SECONDS + 10,
)
async def execute_code_review(task_id: str) -> dict[str, object]:
    """原子领取并执行一条代码审查任务。"""
    async with async_db_session.begin() as db:
        claimed = await code_review_execution_service.claim(db, task_id)
    if claimed is None:
        log.info(f'代码审查任务 {task_id} 已被领取或已结束，跳过重复投递')
        return {'task_id': task_id, 'skipped': True}

    task, attempt = claimed

    async def save_batch_progress(batch_executions: list[dict[str, object]]) -> None:
        async with async_db_session.begin() as db:
            await code_review_execution_service.save_batch_executions(db, attempt.id, batch_executions)

    try:
        async with asyncio.timeout(settings.CODE_REVIEW_TASK_TIMEOUT_SECONDS):
            result = await code_review_agent_service.run(task, batch_progress=save_batch_progress)
        try:
            code_review_agent_service.validate(task, result)
        except ValueError as exc:
            usage = result.model_calls[-1] if result.model_calls else ModelUsage(settings.CODE_REVIEW_MODEL, 0)
            raise AgentExecutionError(str(exc), model_usage=usage, tool_calls=result.tool_calls) from exc
        async with async_db_session.begin() as db:
            await code_review_execution_service.succeed(db, task, attempt, result)
    except (TimeoutError, SoftTimeLimitExceeded) as exc:
        reason = f'代码审查执行超时: {exc!s}'
        await _record_failure(task_id, reason, exc)
        return {'task_id': task_id, 'skipped': False, 'status': 'failed', 'reason': reason}
    except Exception as exc:
        reason = f'{type(exc).__name__}: {exc!s}'
        await _record_failure(task_id, reason, exc)
        log.exception(f'代码审查任务 {task_id} 执行失败')
        return {'task_id': task_id, 'skipped': False, 'status': 'failed', 'reason': reason}
    else:
        log.info(f'代码审查任务 {task_id} 执行成功')
        return {'task_id': task_id, 'skipped': False, 'status': 'succeeded'}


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


def dispatch_code_review(task_id: str) -> None:
    """向 Celery 派发代码审查任务。"""
    execute_code_review.delay(task_id)
