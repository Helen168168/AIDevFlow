from sqlalchemy import String, Integer, Boolean, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from backend.database.db import MappedBase
from datetime import datetime


class User(MappedBase):
    __tablename__ = 'sys_user'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment='用户ID')
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, comment='用户名')
    nickname: Mapped[str] = mapped_column(String(50), default='', comment='昵称')
    email: Mapped[str | None] = mapped_column(String(100), nullable=True, comment='邮箱')
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True, comment='手机号')
    
    # 密码存哈希值，不存明文
    password: Mapped[str] = mapped_column(String(128), comment='密码哈希')
    
    # 状态：1=启用，0=禁用
    status: Mapped[int] = mapped_column(Integer, default=1, comment='状态')
    
    # 软删除标记
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, comment='是否删除')
    
    create_time: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), comment='创建时间')
    update_time: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), comment='更新时间')
    
    def __repr__(self):
        return f'<User {self.username}>'