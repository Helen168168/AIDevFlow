from sqlalchemy import Select, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy_crud_plus import CRUDPlus

from backend.app.code_review.model import CodeReviewTask
from backend.app.code_review.schema.task import CreateCodeReviewTaskParam
from backend.database.db import uuid4_str
from backend.utils.timezone import timezone


class CRUDCodeReviewTask(CRUDPlus[CodeReviewTask]):
    """代码审查任务数据库操作类。"""

    async def create_or_get(self, db: AsyncSession, obj: CreateCodeReviewTaskParam) -> str:
        """原子创建任务；幂等键冲突时返回已有任务 ID。"""
        task_id = uuid4_str()
        values = obj.model_dump(mode='json')
        statement = (
            insert(CodeReviewTask)
            .values(task_id=task_id, status='pending', created_time=timezone.now(), **values)
            .on_conflict_do_nothing(
                index_elements=['repository', 'pull_request_number', 'commit_sha'],
            )
            .returning(CodeReviewTask.task_id)
        )
        created_task_id = await db.scalar(statement)
        if created_task_id is not None:
            return created_task_id

        existing_statement = select(CodeReviewTask.task_id).where(
            CodeReviewTask.repository == obj.repository,
            CodeReviewTask.pull_request_number == obj.pull_request_number,
            CodeReviewTask.commit_sha == obj.commit_sha,
        )
        existing_task_id = await db.scalar(existing_statement)
        if existing_task_id is None:
            raise RuntimeError('代码审查任务幂等写入失败')
        return existing_task_id

    async def get_select(self) -> Select:
        """获取按创建时间倒序排列的任务列表查询。"""
        return await self.select_order('created_time', 'desc', deleted=0)


code_review_task_dao: CRUDCodeReviewTask = CRUDCodeReviewTask(CodeReviewTask)
