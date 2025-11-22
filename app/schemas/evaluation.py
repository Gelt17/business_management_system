from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional
from datetime import datetime

from app.utils.validators import business_validators

class EvaluationBase(BaseModel):
    score: int
    comment: Optional[str] = None
    
    @field_validator('score')
    def validate_score(cls, v):
        return business_validators.validate_evaluation_score(v)
    
    @field_validator('comment')
    def validate_comment(cls, v):
        if v and len(v) > 1000:
            raise ValueError("Comment must be less than 1000 characters")
        return v
    
    
class EvaluationCreate(EvaluationBase):
    task_id: int

class EvaluationUpdate(BaseModel):
    score: Optional[int] = None
    comment: Optional[str] = None
    
    @field_validator('score')
    def validate_score(cls, v):
        if v is None:
            return v
        return business_validators.validate_evaluation_score(v)
    
    @field_validator('comment')
    def validate_comment(cls, v):
        if v and len(v) > 1000:
            raise ValueError("Comment must be less than 1000 characters")
        return v
    
    
class EvaluationResponse(EvaluationBase):
    id: int
    task_id: int
    evaluator_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class EvaluationWithDetailsResponse(EvaluationResponse):
    evaluator_name: Optional[str] = None
    task_title: Optional[str] = None


