from pydantic import BaseModel, ConfigDict, EmailStr, field_validator
from typing import Optional

from app.models import UserRole
from app.utils.validators import pydantic_validate_email, pydantic_validate_password

class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    role: Optional[UserRole] = UserRole.USER
    
    @field_validator('email')
    def validate_email(cls, v):
        return pydantic_validate_email(cls, v)
    
    model_config = ConfigDict(use_enum_values=True)


class UserCreate(UserBase):
    password: str
    
    @field_validator('password')
    def validate_password(cls, v):
        return pydantic_validate_password(cls, v)


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    
    @field_validator('email')
    def validate_email(cls, v):
        if v is None:
            return v
        return pydantic_validate_email(cls, v)
    
    @field_validator('password')
    def validate_password(cls, v):
        if v is None:
            return v
        return pydantic_validate_password(cls, v)


class UserResponse(UserBase):
    id: int
    is_active: bool
        
    model_config = ConfigDict(use_enum_values=True, from_attributes=True)


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None