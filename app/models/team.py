from sqlalchemy import String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING, Optional
from datetime import datetime
from sqlalchemy.sql import func

from app.database import Base

if TYPE_CHECKING:
    from .user import User
    from .user_team import UserTeam
    from .task import Task
    from .meeting import Meeting

class Team(Base):
    __tablename__ = "teams"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    creator: Mapped["User"] = relationship(back_populates="created_teams")
    members: Mapped[list["UserTeam"]] = relationship(back_populates="team")
    tasks: Mapped[list["Task"]] = relationship(back_populates="team")
    meetings: Mapped[list["Meeting"]] = relationship(back_populates="team")
    
    def __repr__(self) -> str:
        return f"<Team(id={self.id}, name={self.name})>"
    