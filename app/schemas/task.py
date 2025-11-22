from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional
from datetime import datetime

from app.utils.validators import pydantic_validate_task_title
from app.models.task import TaskStatus

class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.OPEN
    deadline: Optional[datetime] = None
    
    @field_validator('title')
    def validate_task_title(cls, v):
        return pydantic_validate_task_title(cls, v)
    
    @field_validator('deadline')
    def validator_deadline(cls, v):
        if v and v <= datetime.now():
            raise ValueError("Deadline must be in the future")
        return v
    
    model_config = ConfigDict(use_enum_values=True)

class TaskCreate(TaskBase):
    assignee_id: int
    team_id: int
    
    @field_validator('description')
    def validate_description(cls, v):
        if v and len(v) > 2000:
            raise ValueError("Description must be less than 2000 characters")
        return v


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    deadline: Optional[datetime] = None
    assignee_id: Optional[int] = None
    
    @field_validator('title')
    def validate_task_title(cls, v):
        return pydantic_validate_task_title(cls, v)
    
    @field_validator('deadline')
    def validator_deadline(cls, v):
        if v and v <= datetime.now():
            raise ValueError("Deadline must be in the future")
        return v
    
    @field_validator('description')
    def validate_description(cls, v):
        if v and len(v) > 2000:
            raise ValueError("Description must be less than 2000 characters")
        return v
    model_config = ConfigDict(use_enum_values=True)
    

class TaskResponse(TaskBase):
    id: int
    creator_id: int
    assignee_id: int
    team_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    model_config = model_config = ConfigDict(use_enum_values=True, from_attributes=True)


class TaskWithDetailsResponse(TaskResponse):
    creator_name: Optional[str] = None
    assignee_name: Optional[str] = None
    team_name: Optional[str] = None


class TaskStatisticsResponse(BaseModel):
    total: int
    open: int
    in_progress: int
    completed: int
    completion_rate: float

class TaskFilter(BaseModel):
    team_id: Optional[int] = None
    assignee_id: Optional[int] = None
    creator_id: Optional[int] = None
    status: Optional[TaskStatus] = None
    skip: int = 0
    limit: int = 100
    
    model_config = ConfigDict(use_enum_values=True)


class TaskStatusUpdate(BaseModel):
    status: TaskStatus
    
    model_config = ConfigDict(use_enum_values=True)


class TaskReassign(BaseModel):
    assignee_id: int