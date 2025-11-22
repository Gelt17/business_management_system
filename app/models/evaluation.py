from sqlalchemy import Integer, Text, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING, Optional
from datetime import datetime
from sqlalchemy.sql import func

from app.database import Base

if TYPE_CHECKING: 
    from .user import User
    from .task import Task

class Evaluation(Base):
    __tablename__ = "evaluations"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text)
    
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"), nullable=False)
    evaluator_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    task: Mapped["Task"] = relationship(back_populates="evaluations")
    evaluator: Mapped["User"] = relationship(back_populates="given_evaluations")
    
    def __repr__(self) -> str:
        return f"<Evaluation(id={self.id}, task_id={self.task_id}, score={self.score})>"
    
    __table_args__ = (
        CheckConstraint('score >= 1 AND score <= 5', name='check_score_range'),
    )