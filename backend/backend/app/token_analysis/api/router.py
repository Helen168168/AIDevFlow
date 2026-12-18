from fastapi import APIRouter

from backend.app.token_analysis.api.v1.usage import router as usage_router
from backend.core.conf import settings

v1 = APIRouter(prefix=settings.FASTAPI_API_V1_PATH, tags=['Token analysis'])
v1.include_router(usage_router, prefix='/token-analysis')
