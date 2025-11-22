from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING, Optional
import enum

from app.database import Base

if TYPE_CHECKING:
    from .team import Team
    from .user_team import UserTeam
    from .task import Task
    from .meeting import Meeting
    from .evaluation import Evaluation

class UserRole(enum.Enum):
    """Роли пользователей в системе"""
    USER = "user"
    MANAGER = "manager"
    ADMIN = "admin"

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255))
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole), default=UserRole.USER)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), onupdate=func.now())
    
    teams: Mapped[list["UserTeam"]] = relationship(back_populates="user") # type: ignore
    created_teams: Mapped[list["Team"]] = relationship(back_populates="creator")
    created_tasks: Mapped[list["Task"]] = relationship(back_populates="creator", foreign_keys="Task.creator_id")
    assigned_tasks: Mapped[list["Task"]] = relationship(back_populates="assignee", foreign_keys="Task.assignee_id")
    organized_meetings: Mapped[list["Meeting"]] = relationship(back_populates="organizer")
    given_evaluations: Mapped[list["Evaluation"]] = relationship(back_populates="evaluator")
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"