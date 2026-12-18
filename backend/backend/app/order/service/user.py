from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.admin.crud.user import crud_user
from backend.app.admin.schema.user import UserCreate, UserUpdate, UserSearch, UserRead, PageResult
from backend.common.exception import HTTPException, ErrorCode
from backend.common.log import logger


class UserService:
    
    async def get_user_list(self, db: AsyncSession, search: UserSearch) -> PageResult:
        """获取用户列表"""
        users, total = await crud_user.get_list(db, search)
        
        return PageResult(
            items=[UserRead.model_validate(u) for u in users],
            total=total,
            page=search.page,
            size=search.size
        )
    
    async def get_user_detail(self, db: AsyncSession, user_id: int) -> UserRead:
        """获取用户详情"""
        user = await crud_user.get_by_id(db, user_id)
        if not user:
            raise HTTPException(code=ErrorCode.NOT_FOUND, msg='用户不存在')
        
        return UserRead.model_validate(user)
    
    async def create_user(self, db: AsyncSession, data: UserCreate) -> UserRead:
        """创建用户"""
        # 检查用户名是否已存在
        if await crud_user.exists_username(db, data.username):
            raise HTTPException(code=ErrorCode.CONFLICT, msg='用户名已存在')
        
        user = await crud_user.create(db, data)
        logger.info(f'用户创建成功: {user.username}')
        
        return UserRead.model_validate(user)
    
    async def update_user(self, db: AsyncSession, user_id: int, data: UserUpdate) -> UserRead:
        """更新用户"""
        user = await crud_user.get_by_id(db, user_id)
        if not user:
            raise HTTPException(code=ErrorCode.NOT_FOUND, msg='用户不存在')
        
        user = await crud_user.update(db, user, data)
        logger.info(f'用户更新成功: {user.username}')
        
        return UserRead.model_validate(user)
    
    async def delete_user(self, db: AsyncSession, user_id: int) -> None:
        """删除用户"""
        user = await crud_user.get_by_id(db, user_id)
        if not user:
            raise HTTPException(code=ErrorCode.NOT_FOUND, msg='用户不存在')
        
        # 业务规则：不能删除自己
        # 这里可以加更多规则，比如不能删除超级管理员
        
        await crud_user.delete(db, user)
        logger.info(f'用户删除成功: {user.username}')
    
    async def update_status(self, db: AsyncSession, user_id: int, status: int) -> UserRead:
        """更新用户状态（启用/禁用）"""
        user = await crud_user.get_by_id(db, user_id)
        if not user:
            raise HTTPException(code=ErrorCode.NOT_FOUND, msg='用户不存在')
        
        user.status = status
        await db.flush()
        await db.refresh(user)
        
        action = '启用' if status == 1 else '禁用'
        logger.info(f'用户{action}: {user.username}')
        
        return UserRead.model_validate(user)


# 导出单例
user_service = UserService()