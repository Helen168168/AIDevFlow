from fastapi import APIRouter

from backend.app.admin.api.v1 import v1_router

# 创建 admin 模块的路由
admin_router = APIRouter(prefix='/admin', tags=['后台管理'])

# 注册 v1 版本
admin_router.include_router(v1_router, prefix='/v1')
