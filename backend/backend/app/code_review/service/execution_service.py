from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.code_review.model import CodeReviewAttempt, CodeReviewModelCall, CodeReviewTask
from backend.app.code_review.service.agent_service import AgentResult, ModelUsage
from backend.core.conf import settings
from backend.utils.timezone import timezone


class CodeReviewExecutionService:
    """代码审查任务状态机和执行记录服务。"""

    @staticmethod
    async def claim(db: AsyncSession, task_id: str) -> tuple[CodeReviewTask, CodeReviewAttempt] | None:
        started_time = timezone.now()
        statement = (
            update(CodeReviewTask)
            .where(CodeReviewTask.task_id == task_id, CodeReviewTask.status == 'pending')
            .values(status='running', started_time=started_time, finished_time=None, failure_reason=None)
            .returning(CodeReviewTask)
        )
        task = (await db.scalars(statement)).one_or_none()
        if task is None:
            return None
        attempt_number = (
            await db.scalar(
                select(func.coalesce(func.max(CodeReviewAttempt.attempt_number), 0) + 1).where(
                    CodeReviewAttempt.task_pk == task.id,
                ),
            )
        ) or 1
        attempt = CodeReviewAttempt(
            task_pk=task.id,
            attempt_number=attempt_number,
            model=settings.CODE_REVIEW_MODEL if settings.CODE_REVIEW_AGENT_MODE != 'mock' else 'mock',
            instruction_version=settings.CODE_REVIEW_INSTRUCTION_VERSION,
            started_time=started_time,
        )
        db.add(attempt)
        await db.flush()
        return task, attempt

    @staticmethod
    async def succeed(db: AsyncSession, task: CodeReviewTask, attempt: CodeReviewAttempt, result: AgentResult) -> None:
        task = await db.merge(task)
        persisted_attempt = await db.get(CodeReviewAttempt, attempt.id)
        if persisted_attempt is None:
            raise RuntimeError('代码审查执行记录不存在')
        attempt = persisted_attempt
        finished_time = timezone.now()
        duration_ms = round((finished_time - attempt.started_time).total_seconds() * 1000)
        attempt.status = 'succeeded'
        attempt.tool_calls = result.tool_calls
        attempt.finished_time = finished_time
        attempt.duration_ms = duration_ms
        task.status = 'succeeded'
        task.report = result.report.model_dump(mode='json')
        task.finished_time = finished_time
        task.duration_ms = duration_ms
        for usage in result.model_calls:
            db.add(CodeReviewExecutionService._model_call(attempt.id, usage))

    @staticmethod
    async def fail(
        db: AsyncSession,
        task_id: str,
        reason: str,
        *,
        tool_calls: list[dict[str, object]] | None = None,
        usage: ModelUsage | None = None,
    ) -> None:
        task = await db.scalar(select(CodeReviewTask).where(CodeReviewTask.task_id == task_id))
        if task is None or task.status != 'running':
            return
        attempt = await db.scalar(
            select(CodeReviewAttempt)
            .where(CodeReviewAttempt.task_pk == task.id, CodeReviewAttempt.status == 'running')
            .order_by(CodeReviewAttempt.attempt_number.desc()),
        )
        finished_time = timezone.now()
        task.status = 'failed'
        task.failure_reason = reason
        task.finished_time = finished_time
        task.duration_ms = (
            round((finished_time - task.started_time).total_seconds() * 1000) if task.started_time else None
        )
        if attempt is not None:
            attempt.status = 'failed'
            attempt.failure_reason = reason
            attempt.tool_calls = tool_calls or []
            attempt.finished_time = finished_time
            attempt.duration_ms = round((finished_time - attempt.started_time).total_seconds() * 1000)
            batch_executions = [dict(item) for item in attempt.batch_executions]
            for batch in batch_executions:
                if batch.get('status') == 'running':
                    batch['status'] = 'failed'
                    batch['duration_ms'] = attempt.duration_ms
                    batch['error'] = reason
            attempt.batch_executions = batch_executions
            if usage is not None:
                db.add(CodeReviewExecutionService._model_call(attempt.id, usage))

    @staticmethod
    async def save_batch_executions(
        db: AsyncSession,
        attempt_id: int,
        batch_executions: list[dict[str, object]],
    ) -> None:
        await db.execute(
            update(CodeReviewAttempt)
            .where(CodeReviewAttempt.id == attempt_id, CodeReviewAttempt.status == 'running')
            .values(batch_executions=batch_executions)
        )

    @staticmethod
    async def reset_failed(db: AsyncSession, task_id: str) -> bool:
        result = await db.execute(
            update(CodeReviewTask)
            .where(CodeReviewTask.task_id == task_id, CodeReviewTask.status == 'failed')
            .values(status='pending', failure_reason=None, started_time=None, finished_time=None, duration_ms=None),
        )
        return bool(result.rowcount)

    @staticmethod
    async def stale_running_task_ids(db: AsyncSession) -> list[str]:
        cutoff = timezone.now() - timedelta(seconds=settings.CODE_REVIEW_RUNNING_STALE_SECONDS)
        return list(
            await db.scalars(
                select(CodeReviewTask.task_id).where(
                    CodeReviewTask.status == 'running',
                    CodeReviewTask.started_time < cutoff,
                ),
            )
        )

    @staticmethod
    async def recover_stale(db: AsyncSession, task_id: str) -> bool:
        """将超过阈值的 running 任务恢复为 pending，保留原执行尝试。"""
        cutoff = timezone.now() - timedelta(seconds=settings.CODE_REVIEW_RUNNING_STALE_SECONDS)
        result = await db.execute(
            update(CodeReviewTask)
            .where(
                CodeReviewTask.task_id == task_id,
                CodeReviewTask.status == 'running',
                CodeReviewTask.started_time < cutoff,
            )
            .values(status='pending', failure_reason='人工恢复长期 running 任务'),
        )
        return bool(result.rowcount)

    @staticmethod
    def _model_call(attempt_id: int, usage: ModelUsage) -> CodeReviewModelCall:
        return CodeReviewModelCall(
            attempt_id=attempt_id,
            model=usage.model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cache_read_tokens=usage.cache_read_tokens,
            cache_write_tokens=usage.cache_write_tokens,
            duration_ms=usage.duration_ms,
            succeeded=usage.succeeded,
            error=usage.error,
        )


code_review_execution_service = CodeReviewExecutionService()
