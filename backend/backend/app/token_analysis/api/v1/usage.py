from fastapi import APIRouter

from backend.app.token_analysis.schema import TokenAnalysisData
from backend.app.token_analysis.service import token_usage_service
from backend.common.response.response_schema import ResponseSchemaModel, response_base
from backend.common.security.jwt import DependsJwtAuth
from backend.database.db import CurrentSession

router = APIRouter()


@router.get('', summary='同步并查询 Token 用量', dependencies=[DependsJwtAuth])
async def get_token_analysis(db: CurrentSession) -> ResponseSchemaModel[TokenAnalysisData]:
    data = await token_usage_service.sync_and_get(db)
    return response_base.success(data=data)
