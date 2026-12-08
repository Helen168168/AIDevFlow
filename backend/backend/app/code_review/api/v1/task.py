from fastapi import APIRouter, status

from backend.app.code_review.schema.task import CreateCodeReviewTaskParam, CreateCodeReviewTaskResult
from backend.app.code_review.service.task_service import code_review_task_service
from backend.common.response.response_schema import ResponseSchemaModel, response_base
from backend.database.db import CurrentSessionTransaction

router = APIRouter()


@router.post('', summary='接收 GitHub PR 代码审查任务', status_code=status.HTTP_201_CREATED)
async def create_code_review_task(
    db: CurrentSessionTransaction,
    obj: CreateCodeReviewTaskParam,
) -> ResponseSchemaModel[CreateCodeReviewTaskResult]:
    """创建任务；相同仓库、PR 和提交 SHA 重复请求时返回已有任务 ID。"""
    result = await code_review_task_service.create(db=db, obj=obj)
    return response_base.success(data=result)
