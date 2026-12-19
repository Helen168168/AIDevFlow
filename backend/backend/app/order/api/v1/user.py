from typing import Annotated

from backend.app.admin.service.user import user_service
from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.admin.schema.user import PageResult, UserCreate, UserRead, UserSearch, UserUpdate
from backend.common.response import ResponseModel
from backend.common.security.jwt import Permission, jwt_user
from backend.database.db import db_getter

router = APIRouter(prefix='/user', tags=['用户管理'])


@router.get(
    '/list',
    response_model=ResponseModel[PageResult],
    summary='获取用户列表',
    description='支持按用户名模糊搜索、按状态筛选，带分页',
)
async def get_user_list(
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[UserSearch, Depends()],
    user: Annotated[dict, Depends(jwt_user)],
    perm: Annotated[object, Depends(Permission('sys:user:read'))],
) -> dict[str, object]:
    """
    获取用户列表

    - **username**: 用户名模糊查询（可选）
    - **status**: 状态筛选，1=启用，0=禁用（可选）
    - **page**: 页码，默认1
    - **size**: 每页数量，默认10，最大100
    """
    result = await user_service.get_user_list(db, search)
    return {'code': 200, 'msg': 'success', 'data': result}


@router.get('/detail/{user_id}', response_model=ResponseModel[UserRead], summary='获取用户详情')
async def get_user_detail(
    user_id: Annotated[int, Path(gt=0, description='用户ID')],
    db: Annotated[AsyncSession, Depends(db_getter)],
    user: Annotated[dict, Depends(jwt_user)],
    perm: Annotated[object, Depends(Permission('sys:user:read'))],
) -> dict[str, object]:
    """获取指定用户的详细信息"""
    result = await user_service.get_user_detail(db, user_id)
    return {'code': 200, 'msg': 'success', 'data': result}


@router.post('/create', response_model=ResponseModel[UserRead], summary='创建用户', status_code=201)
async def create_user(
    data: UserCreate,
    db: Annotated[AsyncSession, Depends(db_getter)],
    user: Annotated[dict, Depends(jwt_user)],
    perm: Annotated[object, Depends(Permission('sys:user:create'))],
) -> dict[str, object]:
    """
    创建新用户

    - **username**: 用户名，3-20位，唯一
    - **password**: 密码，6-20位，必须包含字母和数字
    - **nickname**: 昵称（可选）
    - **email**: 邮箱（可选）
    - **phone**: 手机号，11位数字（可选）
    - **status**: 状态，1=启用，0=禁用，默认1
    """
    result = await user_service.create_user(db, data)
    return {'code': 201, 'msg': '创建成功', 'data': result}


@router.put('/update/{user_id}', response_model=ResponseModel[UserRead], summary='更新用户')
async def update_user(
    user_id: Annotated[int, Path(gt=0, description='用户ID')],
    data: UserUpdate,
    db: Annotated[AsyncSession, Depends(db_getter)],
    user: Annotated[dict, Depends(jwt_user)],
    perm: Annotated[object, Depends(Permission('sys:user:update'))],
) -> dict[str, object]:
    """
    更新用户信息

    - 不能修改用户名和密码（需要单独接口）
    - 只更新传入的字段，未传入的字段保持不变
    """
    result = await user_service.update_user(db, user_id, data)
    return {'code': 200, 'msg': '更新成功', 'data': result}


@router.delete('/delete/{user_id}', response_model=ResponseModel[None], summary='删除用户')
async def delete_user(
    user_id: Annotated[int, Path(gt=0, description='用户ID')],
    db: Annotated[AsyncSession, Depends(db_getter)],
    user: Annotated[dict, Depends(jwt_user)],
    perm: Annotated[object, Depends(Permission('sys:user:delete'))],
) -> dict[str, object]:
    """
    删除用户（软删除）

    - 数据不会真正从数据库删除，只是标记为已删除
    - 不能删除自己
    """
    await user_service.delete_user(db, user_id)
    return {'code': 200, 'msg': '删除成功', 'data': None}


@router.patch('/status/{user_id}', response_model=ResponseModel[UserRead], summary='更新用户状态')
async def update_user_status(
    user_id: Annotated[int, Path(gt=0, description='用户ID')],
    status: Annotated[int, Query(ge=0, le=1, description='状态：1启用 0禁用')],
    db: Annotated[AsyncSession, Depends(db_getter)],
    user: Annotated[dict, Depends(jwt_user)],
    perm: Annotated[object, Depends(Permission('sys:user:update'))],
) -> dict[str, object]:
    """启用或禁用用户"""
    result = await user_service.update_status(db, user_id, status)
    return {'code': 200, 'msg': '操作成功', 'data': result}
