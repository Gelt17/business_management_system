from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
from typing import Optional

from app.auth.backend import get_current_active_user
from app.database import get_db
from app.models import User, Task, Meeting
from app.crud.task import get_user_tasks, get_tasks_by_assignee
from app.crud.meeting import get_user_meetings
from app.models.team import Team
from app.models.user_team import UserTeam
from app.schemas.meeting import MeetingResponse
from app.utils.pagination import PaginatedResponse

router = APIRouter(prefix="/calendar", tags=["calendar"])

class CalendarEvent(BaseModel):
    id: int
    type: str
    title: str
    description: Optional[str] = None
    start_time: datetime
    end_time: datetime
    status: Optional[str] = None
    team_id: Optional[int] = None

@router.get("/", response_model=list[CalendarEvent])
def get_calendar_events(
    start_date: date = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: date = Query(..., description="End date in YYYY-MM-DD format"),
    event_type: Optional[str] = Query(None, description="Filter by event type: 'task', 'meeting', or None for all"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Получить события календаря (задачи и встречи) для текущего пользователя за период
    """
    start_datetime = datetime(start_date.year, start_date.month, start_date.day, 0, 0, 0)
    end_datetime = datetime(end_date.year, end_date.month, end_date.day, 23, 59, 59)
    
    events = []
    
    # Получаем задачи пользователя
    if event_type in [None, 'task']:
        # Используем корректный метод для получения задач пользователя
        tasks_query = db.query(Task).join(UserTeam).filter(
            UserTeam.user_id == current_user.id,
            UserTeam.team_id == Task.team_id
        )
        
        tasks = tasks_query.all()
        
        for task in tasks:
            if task.deadline and start_datetime <= task.deadline <= end_datetime:
                events.append(CalendarEvent(
                    id=task.id,
                    type="task",
                    title=task.title,
                    description=task.description,
                    start_time=task.deadline,
                    end_time=task.deadline + timedelta(hours=1),
                    status=task.status.value,
                    team_id=task.team_id
                ))
    
    # Получаем встречи пользователя
    if event_type in [None, 'meeting']:
        # Используем корректный метод для получения встреч пользователя
        meetings_query = db.query(Meeting).join(Team).join(UserTeam).filter(
            UserTeam.user_id == current_user.id,
            UserTeam.team_id == Meeting.team_id
        )
        
        meetings = meetings_query.all()
        
        for meeting in meetings:
            if start_datetime <= meeting.start_time <= end_datetime:
                events.append(CalendarEvent(
                    id=meeting.id,
                    type="meeting",
                    title=meeting.title,
                    description=meeting.description,
                    start_time=meeting.start_time,
                    end_time=meeting.end_time,
                    status="scheduled",
                    team_id=meeting.team_id
                ))
    
    return sorted(events, key=lambda x: x.start_time)

@router.get("/daily")
def get_daily_calendar(
    target_date: date = Query(..., description="Date in YYYY-MM-DD format"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Получить ежедневное расписание
    """
    
    return get_calendar_events(target_date, target_date, None, current_user, db)

@router.get("/monthly")
def get_monthly_calendar(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Получить календарь на месяц
    """
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)
    
    return get_calendar_events(start_date, end_date, None, current_user, db)

@router.get("/upcoming")
def get_upcoming_events(
    days: int = Query(7, ge=1, le=30, description="Number of days to look ahead"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Получить предстоящие события
    """
    start_date = date.today()
    end_date = start_date + timedelta(days=days)
    
    return get_calendar_events(start_date, end_date, None, current_user, db)