from fastapi import APIRouter

from backend.app.code_review.api.v1.task import router as task_router
from backend.core.conf import settings

v1 = APIRouter(prefix=settings.FASTAPI_API_V1_PATH, tags=['代码审查'])

v1.include_router(task_router, prefix='/code-review/tasks')
