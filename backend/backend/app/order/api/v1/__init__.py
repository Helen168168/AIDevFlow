from backend.app.admin.api.user import router as user_router
from fastapi import APIRouter

# 创建 v1 版本的路由
v1_router = APIRouter()

# 注册各个模块的路由
v1_router.include_router(user_router)

# 可以继续注册其他模块
# v1_router.include_router(role_router)
# v1_router.include_router(menu_router)
