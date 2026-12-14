from backend.app.code_review.service.review_service import code_review_service
from backend.app.task.celery import celery_app
from backend.core.conf import settings


@celery_app.task(
    name='code_review.execute',
    soft_time_limit=settings.CODE_REVIEW_TASK_TIMEOUT_SECONDS,
    time_limit=settings.CODE_REVIEW_TASK_TIMEOUT_SECONDS + 10,
)
async def execute_code_review(task_id: str) -> dict[str, object]:
    """Celery transport adapter over the shared code-review service."""
    result = await code_review_service.execute(task_id)
    return {
        'task_id': task_id,
        'status': result.status,
        'build_allowed': result.build_allowed,
        'blocking_reasons': result.blocking_reasons,
    }


def dispatch_code_review(task_id: str) -> None:
    """向 Celery 派发代码审查任务。"""
    execute_code_review.delay(task_id)
