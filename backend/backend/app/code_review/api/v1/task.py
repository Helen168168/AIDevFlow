from fastapi import APIRouter, status

from backend.app.code_review.schema.task import (
    CreateCodeReviewTaskParam,
    CreateCodeReviewTaskResult,
    GetCodeReviewTaskDetail,
)
from backend.app.code_review.service.task_service import code_review_task_service
from backend.common.pagination import DependsPagination, PageData
from backend.common.response.response_schema import ResponseSchemaModel, response_base
from backend.common.security.jwt import DependsJwtAuth
from backend.database.db import CurrentSession, CurrentSessionTransaction

router = APIRouter()


@router.get(
    '',
    summary='分页获取代码审查任务',
    dependencies=[DependsJwtAuth, DependsPagination],
)
async def get_code_review_tasks(
    db: CurrentSession,
) -> ResponseSchemaModel[PageData[GetCodeReviewTaskDetail]]:
    """默认按创建时间倒序返回任务列表。"""
    page_data = await code_review_task_service.get_list(db=db)
    return response_base.success(data=page_data)


@router.post('', summary='接收 GitHub PR 代码审查任务', status_code=status.HTTP_201_CREATED)
async def create_code_review_task(
    db: CurrentSessionTransaction,
    obj: CreateCodeReviewTaskParam,
) -> ResponseSchemaModel[CreateCodeReviewTaskResult]:
    """创建任务；相同仓库、PR 和提交 SHA 重复请求时返回已有任务 ID。"""
    result = await code_review_task_service.create(db=db, obj=obj)
    return response_base.success(data=result)
