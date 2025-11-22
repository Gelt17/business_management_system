from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime

from app.models import TeamRole
from app.schemas.user import UserResponse
from app.utils.validators import pydantic_validate_team_name

class TeamBase(BaseModel):
    name: str
    description: Optional[str] = None
    
    @field_validator('name')
    def validate_team_name(cls, v):
        return pydantic_validate_team_name(cls, v)


class TeamCreate(TeamBase):
    pass 


class TeamUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    
    @field_validator('name')
    def validate_team_name(cls, v):
        if v is None:
            return v
        return pydantic_validate_team_name(cls, v)


class TeamResponse(TeamBase):
    id: int
    created_by: int
    created_at: datetime
    
    model_config = {"from_attributes": True}


class TeamWithMembersResponse(TeamResponse):
    members: list[UserResponse] = []


class UserTeamBase(BaseModel):
    user_id: int
    team_id: int
    role: TeamRole


class UserTeamResponse(UserTeamBase):
    joined_at: datetime

    model_config = {"from_attributes": True}


class AddUserToRequest(BaseModel):
    user_id: int
    role: TeamRole = TeamRole.MEMBER


class UpdateUserRoleRequest(BaseModel):
    role: TeamRole