from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional
from datetime import datetime

from app.utils.validators import business_validators

class MeetingBase(BaseModel):
    title: str
    description: Optional[str] = None
    start_time: datetime
    end_time: datetime
    
    @field_validator('title')
    def validate_title(cls, v):
        if len(v) < 3:
            raise ValueError("Title must be at least 3 characters long")
        if len(v) > 200:
            raise ValueError("Title must be less than 200 characters")
        return v
    
    @field_validator('description')
    def validate_description(cls, v):
        if v and len(v) > 1000:
            raise ValueError("Description must be less than 1000 characters")
        return v
    
    @field_validator('end_time')
    def validate_time_range(cls, v, info):
        if 'start_time' in info.data and v <= info.data['start_time']:
            raise ValueError("End time must be after start time")
        return v


class MeetingCreate(MeetingBase):
    team_id: int
    participant_ids: list[int] = []
    
    @field_validator('participant_ids')
    def validate_participants(cls, v):
        if not v:
            raise ValueError("At least one participant is required")
        return v
    

class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    participant_ids: Optional[list[int]] = None
    
    @field_validator('title')
    def validate_title(cls, v):
        if v is not None:
            if len(v) < 3:
                raise ValueError("Title must be at least 3 characters long")
            if len(v) > 200:
                raise ValueError("Title must be less than 200 characters")
        return v
    
    @field_validator('description')
    def validate_description(cls, v):
        if v and len(v) > 1000:
            raise ValueError("Description must be less than 1000 characters")
        return v
    

class MeetingResponse(MeetingBase):
    id: int
    organizer_id: int
    team_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class MeetingWithParticipantsResponse(MeetingResponse):
    participants: list = []
    organizer_name: Optional[str] = None
    team_name: Optional[str] = None


class MeetingParticipant(BaseModel):
    user_id: int
    meeting_id: int


class TimeSlot(BaseModel):
    start_time: datetime
    end_time: datetime
