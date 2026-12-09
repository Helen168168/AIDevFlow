from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.code_review.crud.crud_task import code_review_task_dao
from backend.app.code_review.schema.task import CreateCodeReviewTaskParam, CreateCodeReviewTaskResult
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
        return await paging_data(db, task_select)


code_review_task_service: CodeReviewTaskService = CodeReviewTaskService()
