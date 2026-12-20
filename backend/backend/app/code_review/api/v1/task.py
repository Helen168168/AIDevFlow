from fastapi import APIRouter, BackgroundTasks, status

from backend.app.code_review.schema.task import (
    CodeReviewCiResult,
    CodeReviewTaskExecutionDetail,
    CreateCodeReviewTaskParam,
    CreateCodeReviewTaskResult,
    DispatchCodeReviewTaskResult,
    GetCodeReviewTaskDetail,
    LocalStagedReviewPreview,
)
from backend.app.code_review.security import DependsCodeReviewCiAuth
from backend.app.code_review.service.execution_service import code_review_execution_service
from backend.app.code_review.service.local_staged_service import LOCAL_REPOSITORY, read_staged_review
from backend.app.code_review.service.review_service import code_review_service
from backend.app.code_review.service.task_service import code_review_task_service
from backend.common.exception import errors
from backend.common.log import log
from backend.common.pagination import DependsPagination, PageData
from backend.common.response.response_schema import ResponseSchemaModel, response_base
from backend.common.security.jwt import DependsJwtAuth
from backend.database.db import CurrentSession

router = APIRouter()


@router.get(
    '/{task_id}/ci-result',
    summary='Get the persisted code review result for CI',
    dependencies=[DependsCodeReviewCiAuth],
)
async def get_code_review_ci_result(
    task_id: str,
    db: CurrentSession,
) -> ResponseSchemaModel[CodeReviewCiResult]:
    """Expose the persisted review decision without the protected execution trace."""
    result = await code_review_task_service.get_ci_result(db=db, task_id=task_id)
    if result is None:
        raise errors.NotFoundError(msg='Code review task does not exist')
    return response_base.success(data=result)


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


@router.post(
    '',
    summary='接收 GitHub PR 代码审查任务',
    dependencies=[DependsCodeReviewCiAuth],
    status_code=status.HTTP_201_CREATED,
)
async def create_code_review_task(
    background_tasks: BackgroundTasks,
    db: CurrentSession,
    obj: CreateCodeReviewTaskParam,
) -> ResponseSchemaModel[CreateCodeReviewTaskResult]:
    """创建任务；相同仓库、PR 和提交 SHA 重复请求时返回已有任务 ID。"""
    if obj.repository == LOCAL_REPOSITORY:
        raise errors.RequestError(msg='本地暂存区任务必须从本地审查入口创建')
    result = await code_review_service.create(db=db, obj=obj)
    await db.commit()
    background_tasks.add_task(_dispatch_code_review, result.task_id)
    return response_base.success(data=result)


def _dispatch_code_review(task_id: str) -> None:
    """Publish a persisted task after the create response has been sent."""
    try:
        from backend.app.task.tasks.code_review.tasks import dispatch_code_review

        dispatch_code_review(task_id)
    except Exception:
        log.exception(f'代码审查任务 {task_id} 自动派发失败，任务保留 pending，可人工补发')


@router.get('/local/staged', summary='预览本地暂存文件', dependencies=[DependsJwtAuth])
async def preview_local_staged_review() -> ResponseSchemaModel[LocalStagedReviewPreview]:
    staged_review = await read_staged_review()
    return response_base.success(
        data=LocalStagedReviewPreview(
            files=staged_review.files,
            snapshot=staged_review.snapshot,
        )
    )


@router.post(
    '/local/staged',
    summary='创建待分析的本地暂存区审查',
    dependencies=[DependsJwtAuth],
    status_code=status.HTTP_201_CREATED,
)
async def create_local_staged_review(
    db: CurrentSession,
) -> ResponseSchemaModel[CreateCodeReviewTaskResult]:
    # 在服务端读取并固化当前暂存快照，客户端不上传源码或快照标识。
    # 此步骤只创建 pending 任务；模型调用只能由显式 dispatch 接口触发。
    staged_review = await read_staged_review()
    if staged_review.task is None:
        raise errors.RequestError(msg='暂存区没有可审核的源码变更')
    result = await code_review_service.create(db=db, obj=staged_review.task)
    await db.commit()
    return response_base.success(data=result)


@router.get('/{task_id}', summary='获取代码审查执行详情', dependencies=[DependsJwtAuth])
async def get_code_review_task_detail(
    task_id: str,
    db: CurrentSession,
) -> ResponseSchemaModel[CodeReviewTaskExecutionDetail]:
    detail = await code_review_task_service.get_execution_detail(db=db, task_id=task_id)
    if detail is None:
        raise errors.NotFoundError(msg='代码审查任务不存在')
    return response_base.success(data=detail)


@router.get('/running/stale', summary='查询长期运行的代码审查任务', dependencies=[DependsJwtAuth])
async def get_stale_code_review_tasks(db: CurrentSession) -> ResponseSchemaModel[list[str]]:
    task_ids = await code_review_execution_service.stale_running_task_ids(db)
    return response_base.success(data=task_ids)


@router.post('/{task_id}/dispatch', summary='人工补发代码审查任务', dependencies=[DependsJwtAuth])
async def dispatch_code_review_task(
    task_id: str,
    db: CurrentSession,
) -> ResponseSchemaModel[DispatchCodeReviewTaskResult]:
    detail = await code_review_task_service.get_execution_detail(db=db, task_id=task_id)
    if detail is None:
        raise errors.NotFoundError(msg='代码审查任务不存在')
    if detail['status'] != 'pending':
        raise errors.ConflictError(msg=f'任务状态为 {detail["status"]}，仅 pending 可补发')
    try:
        from backend.app.task.tasks.code_review.tasks import dispatch_code_review

        dispatch_code_review(task_id)
    except Exception as exc:
        log.exception(f'代码审查任务 {task_id} 人工派发失败')
        raise errors.ServerError(msg='Celery 派发失败，任务仍保留 pending') from exc
    return response_base.success(data=DispatchCodeReviewTaskResult(task_id=task_id, dispatched=True))


@router.post('/{task_id}/retry', summary='人工重试失败的代码审查任务', dependencies=[DependsJwtAuth])
async def retry_code_review_task(task_id: str, db: CurrentSession) -> ResponseSchemaModel[DispatchCodeReviewTaskResult]:
    reset = await code_review_execution_service.reset_failed(db, task_id)
    if not reset:
        detail = await code_review_task_service.get_execution_detail(db=db, task_id=task_id)
        if detail is None:
            raise errors.NotFoundError(msg='代码审查任务不存在')
        raise errors.ConflictError(msg=f'任务状态为 {detail["status"]}，仅 failed 可重试')
    await db.commit()
    try:
        from backend.app.task.tasks.code_review.tasks import dispatch_code_review

        dispatch_code_review(task_id)
    except Exception as exc:
        log.exception(f'代码审查任务 {task_id} 重试派发失败')
        raise errors.ServerError(msg='Celery 派发失败，任务已恢复 pending，可再次补发') from exc
    return response_base.success(data=DispatchCodeReviewTaskResult(task_id=task_id, dispatched=True))


@router.post('/{task_id}/recover', summary='人工恢复长期运行的代码审查任务', dependencies=[DependsJwtAuth])
async def recover_code_review_task(
    task_id: str,
    db: CurrentSession,
) -> ResponseSchemaModel[DispatchCodeReviewTaskResult]:
    recovered = await code_review_execution_service.recover_stale(db, task_id)
    if not recovered:
        raise errors.ConflictError(msg='任务不存在、未处于 running，或尚未达到超时恢复阈值')
    await db.commit()
    try:
        from backend.app.task.tasks.code_review.tasks import dispatch_code_review

        dispatch_code_review(task_id)
    except Exception as exc:
        log.exception(f'代码审查任务 {task_id} 恢复派发失败')
        raise errors.ServerError(msg='Celery 派发失败，任务已恢复 pending，可人工补发') from exc
    return response_base.success(data=DispatchCodeReviewTaskResult(task_id=task_id, dispatched=True))
