from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from backend.app.admin.model.user import User
from backend.app.admin.schema.user import UserCreate, UserUpdate, UserSearch
from backend.common.security.password import get_password_hash


class CRUDUser:
    
    async def get_by_id(self, db: AsyncSession, user_id: int) -> User | None:
        """根据 ID 获取用户"""
        stmt = select(User).where(User.id == user_id, User.is_deleted == False)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_by_username(self, db: AsyncSession, username: str) -> User | None:
        """根据用户名获取用户（用于登录和唯一性校验）"""
        stmt = select(User).where(User.username == username, User.is_deleted == False)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_list(self, db: AsyncSession, search: UserSearch) -> tuple[list[User], int]:
        """
        获取用户列表（带分页和搜索）
        返回：(用户列表, 总数)
        """
        # 构建查询条件
        conditions = [User.is_deleted == False]
        
        if search.username:
            conditions.append(User.username.like(f'%{search.username}%'))
        
        if search.status is not None:
            conditions.append(User.status == search.status)
        
        # 查询总数
        count_stmt = select(func.count(User.id)).where(and_(*conditions))
        total_result = await db.execute(count_stmt)
        total = total_result.scalar()
        
        # 查询列表（带分页）
        offset = (search.page - 1) * search.size
        list_stmt = (
            select(User)
            .where(and_(*conditions))
            .order_by(User.create_time.desc())
            .offset(offset)
            .limit(search.size)
        )
        result = await db.execute(list_stmt)
        users = result.scalars().all()
        
        return list(users), total
    
    async def create(self, db: AsyncSession, data: UserCreate) -> User:
        """创建用户"""
        # 密码哈希
        hashed_password = get_password_hash(data.password)
        
        user = User(
            username=data.username,
            nickname=data.nickname,
            email=data.email,
            phone=data.phone,
            password=hashed_password,
            status=data.status
        )
        db.add(user)
        await db.flush()  # 获取 user.id
        await db.refresh(user)  # 刷新获取 create_time 等字段
        return user
    
    async def update(self, db: AsyncSession, user: User, data: UserUpdate) -> User:
        """更新用户"""
        update_data = data.model_dump(exclude_unset=True)  # 只更新传入的字段
        
        for key, value in update_data.items():
            setattr(user, key, value)
        
        await db.flush()
        await db.refresh(user)
        return user
    
    async def delete(self, db: AsyncSession, user: User) -> None:
        """软删除用户"""
        user.is_deleted = True
        await db.flush()
    
    async def exists_username(self, db: AsyncSession, username: str, exclude_id: int | None = None) -> bool:
        """检查用户名是否存在（用于唯一性校验）"""
        stmt = select(User.id).where(User.username == username, User.is_deleted == False)
        
        if exclude_id:
            stmt = stmt.where(User.id != exclude_id)
        
        result = await db.execute(stmt)
        return result.scalar_one_or_none() is not None


# 导出单例
crud_user = CRUDUser()