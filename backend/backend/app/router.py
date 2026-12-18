from fastapi import APIRouter

from backend.app.admin.api.router import v1 as admin_v1
from backend.app.code_review.api.router import v1 as code_review_v1
from backend.app.task.api.router import v1 as task_v1
from backend.app.token_analysis.api.router import v1 as token_analysis_v1

router = APIRouter()

router.include_router(admin_v1)
router.include_router(code_review_v1)
router.include_router(task_v1)
router.include_router(token_analysis_v1)
