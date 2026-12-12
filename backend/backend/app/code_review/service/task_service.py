from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.code_review.crud.crud_task import code_review_task_dao
from backend.app.code_review.model import CodeReviewAttempt, CodeReviewModelCall, CodeReviewTask
from backend.app.code_review.schema.task import (
    CodeReviewCiResult,
    CodeReviewReport,
    CreateCodeReviewTaskParam,
    CreateCodeReviewTaskResult,
    GetCodeReviewTaskDetail,
)
from backend.common.pagination import paging_data


class CodeReviewTaskService:
    """代码审查任务服务类。"""

    @staticmethod
    async def create(*, db: AsyncSession, obj: CreateCodeReviewTaskParam) -> CreateCodeReviewTaskResult:
        """创建或获取幂等代码审查任务。"""
        task_id = await code_review_task_dao.create_or_get(db, obj)
        return CreateCodeReviewTaskResult(task_id=task_id)

    @staticmethod
    async def get_list(*, db: AsyncSession) -> dict[str, Any]:
        """分页获取代码审查任务，默认最新任务在前。"""
        task_select = await code_review_task_dao.get_select()
        return await paging_data(
            db,
            task_select,
            transformer=lambda items: [GetCodeReviewTaskDetail.model_validate(item) for item in items],
        )

    @staticmethod
    async def get_execution_detail(*, db: AsyncSession, task_id: str) -> dict[str, Any] | None:
        task = await db.scalar(select(CodeReviewTask).where(CodeReviewTask.task_id == task_id))
        if task is None:
            return None
        attempts = list(
            await db.scalars(
                select(CodeReviewAttempt)
                .where(CodeReviewAttempt.task_pk == task.id)
                .order_by(CodeReviewAttempt.attempt_number),
            )
        )
        usage_row = (
            await db.execute(
                select(
                    func.sum(CodeReviewModelCall.input_tokens),
                    func.sum(CodeReviewModelCall.output_tokens),
                    func.sum(CodeReviewModelCall.cache_read_tokens),
                    func.sum(CodeReviewModelCall.cache_write_tokens),
                    func.sum(CodeReviewModelCall.duration_ms),
                )
                .join(CodeReviewAttempt, CodeReviewAttempt.id == CodeReviewModelCall.attempt_id)
                .where(CodeReviewAttempt.task_pk == task.id),
            )
        ).one()
        return {
            'id': task.id,
            'task_id': task.task_id,
            'repository': task.repository,
            'pull_request_number': task.pull_request_number,
            'commit_sha': task.commit_sha,
            'commit_message': task.commit_message,
            'ci_results': task.ci_results,
            'status': task.status,
            'created_time': task.created_time,
            'report': task.report,
            'failure_reason': task.failure_reason,
            'started_time': task.started_time,
            'finished_time': task.finished_time,
            'duration_ms': task.duration_ms,
            'attempts': [
                {
                    'attempt_number': attempt.attempt_number,
                    'status': attempt.status,
                    'model': attempt.model,
                    'instruction_version': attempt.instruction_version,
                    'tool_calls': attempt.tool_calls,
                    'batch_executions': attempt.batch_executions,
                    'failure_reason': attempt.failure_reason,
                    'started_time': attempt.started_time,
                    'finished_time': attempt.finished_time,
                    'duration_ms': attempt.duration_ms,
                }
                for attempt in attempts
            ],
            'usage': {
                'input_tokens': usage_row[0],
                'output_tokens': usage_row[1],
                'cache_read_tokens': usage_row[2],
                'cache_write_tokens': usage_row[3],
                'model_duration_ms': usage_row[4],
            },
        }

    @staticmethod
    async def get_ci_result(*, db: AsyncSession, task_id: str) -> CodeReviewCiResult | None:
        """Return the persisted Agent result as a deterministic CI build gate."""
        task = await db.scalar(select(CodeReviewTask).where(CodeReviewTask.task_id == task_id))
        if task is None:
            return None
        if task.status in {'pending', 'running'}:
            return CodeReviewCiResult(task_id=task.task_id, status=task.status)
        if task.status == 'failed':
            return CodeReviewCiResult(
                task_id=task.task_id,
                status='failed',
                build_allowed=False,
                blocking_reasons=[task.failure_reason or 'Code review execution failed'],
                failure_reason=task.failure_reason,
            )

        report = CodeReviewReport.model_validate(task.report or {'commit_sha': task.commit_sha})
        blocking_reasons = CodeReviewTaskService.get_blocking_reasons(report)
        return CodeReviewCiResult(
            task_id=task.task_id,
            status='succeeded',
            build_allowed=not blocking_reasons,
            blocking_reasons=blocking_reasons,
            report=report,
        )

    @staticmethod
    def get_blocking_reasons(report: CodeReviewReport) -> list[str]:
        """Treat findings and incomplete review coverage as build-blocking."""
        reasons = [f'{item.code_location}: {item.problem_and_impact}' for item in report.suggestions]
        reasons.extend(
            f'{item.path}: review incomplete ({item.reason})'
            for item in report.unreviewed_files
        )
        return reasons


code_review_task_service: CodeReviewTaskService = CodeReviewTaskService()
