from pydantic import BaseModel, Field, field_validator, ConfigDict
from datetime import datetime
from typing import Optional


# ========== 基础 Schema ==========
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=20, description='用户名')
    nickname: str = Field('', max_length=50, description='昵称')
    email: Optional[str] = Field(None, description='邮箱')
    phone: Optional[str] = Field(None, description='手机号')
    status: int = Field(1, ge=0, le=1, description='状态：1启用 0禁用')
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        if v is None:
            return v
        if '@' not in v:
            raise ValueError('邮箱格式不正确')
        return v
    
    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v):
        if v is None:
            return v
        if not v.isdigit() or len(v) != 11:
            raise ValueError('手机号必须是11位数字')
        return v


# ========== 创建用户 ==========
class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=20, description='密码')
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        # 至少包含一个字母和一个数字
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError('密码必须包含字母和数字')
        return v


# ========== 更新用户 ==========
class UserUpdate(BaseModel):
    nickname: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[int] = Field(None, ge=0, le=1)
    # 注意：更新时不能改用户名和密码，需要单独接口


# ========== 查询参数 ==========
class UserSearch(BaseModel):
    username: Optional[str] = Field(None, description='用户名模糊查询')
    status: Optional[int] = Field(None, ge=0, le=1, description='状态筛选')
    page: int = Field(1, ge=1, description='页码')
    size: int = Field(10, ge=1, le=100, description='每页数量')


# ========== 返回数据 ==========
class UserRead(UserBase):
    id: int
    create_time: datetime
    update_time: datetime
    
    model_config = ConfigDict(from_attributes=True)  # 关键：允许从 ORM 对象读取


# ========== 分页结果 ==========
class PageResult(BaseModel):
    items: list[UserRead]
    total: int
    page: int
    size: int