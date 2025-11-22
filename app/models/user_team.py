from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
from sqlalchemy import Enum as SQLEnum
from datetime import datetime
from sqlalchemy.sql import func
from typing import TYPE_CHECKING

from app.database import Base

if TYPE_CHECKING:
    from .user import User
    from .team import Team

class TeamRole(enum.Enum):
    MEMBER = "member"
    MANAGER = "manager"
    ADMIN = "admin"

class UserTeam(Base):
    __tablename__ = "user_teams"
    
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), primary_key=True)
    
    role: Mapped[TeamRole] = mapped_column(SQLEnum(TeamRole), default=TeamRole.MEMBER)
    joined_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    user: Mapped["User"] = relationship(back_populates="teams")
    team: Mapped["Team"] = relationship(back_populates="members")
    
    def __repr__(self) -> str:
        return f"<UserTeam(user_id={self.user_id}, team_id={self.team_id}, role={self.role})>"