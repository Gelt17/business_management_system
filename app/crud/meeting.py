from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from sqlalchemy import and_, or_
from datetime import datetime

from app.models import Meeting, User, Team
from app.models.user_team import UserTeam
from app.schemas.meeting import MeetingCreate, MeetingUpdate

def create_meeting(db: Session, meeting_create: MeetingCreate, organizer_id: int) -> Meeting:
    """Создать новую встречу"""
    try:
        db_meeting = Meeting(
            title=meeting_create.title,
            description=meeting_create.description,
            start_time=meeting_create.start_time,
            end_time=meeting_create.end_time,
            organizer_id=organizer_id,
            team_id=meeting_create.team_id
        )
        db.add(db_meeting)
        db.commit()
        db.refresh(db_meeting)
        return db_meeting
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def get_meeting(db: Session, meeting_id: int) -> Optional[Meeting]:
    """Получить встречу по ID"""
    return db.query(Meeting).filter(Meeting.id == meeting_id).first()

def get_meetings_by_team(db: Session, team_id: int, skip: int = 0, limit: int = 100) -> list[Meeting]:
    """Получить все встречи команды"""
    return db.query(Meeting).filter(Meeting.team_id == team_id).offset(skip).limit(limit).all()

def get_meetings_by_organizer(db: Session, organizer_id: int, skip: int = 0, limit: int = 100) -> list[Meeting]:
    """Получить все встречи, созданные пользователем"""
    return db.query(Meeting).filter(Meeting.organizer_id == organizer_id).offset(skip).limit(limit).all()

def get_user_meetings(db: Session, user_id: int, skip: int = 0, limit: int = 100) -> list[Meeting]:
    """Получить все встречи пользователя (где он участник команды)"""
    
    # Сначала получаем ID команд, в которых состоит пользователь
    team_ids = db.query(UserTeam.team_id).filter(UserTeam.user_id == user_id).subquery()
    
    # Затем получаем встречи из этих команд
    return db.query(Meeting).filter(Meeting.team_id.in_(team_ids)).offset(skip).limit(limit).all() # type: ignore

def update_meeting(db: Session, meeting_id: int, meeting_update: MeetingUpdate) -> Optional[Meeting]:
    """Обновить встречу"""
    try:
        meeting = get_meeting(db, meeting_id)
        if not meeting:
            return None
        
        upadate_data = meeting_update.model_dump(exclude_unset=True)
        for field, value in upadate_data.items():
            setattr(meeting, field, value)
        
        db.commit()
        db.refresh(meeting)
        return meeting
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def delete_meeting(db: Session, meeting_id: int) -> bool:
    """Удалить встречу"""
    try:
        meeting = get_meeting(db, meeting_id)
        if not meeting:
            return False
        
        db.delete(meeting)
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def check_time_conflict(db: Session, user_id: int, start_time: datetime, end_time: datetime, exclude_meeting_id: Optional[int] = None) -> bool:
    """Проверить, есть ли у пользователя встречи в указанный период"""
    
    query = db.query(Meeting).filter(
        Meeting.organizer_id == user_id,
        or_(
            and_(Meeting.start_time <= start_time, Meeting.end_time > start_time),
            and_(Meeting.start_time < end_time, Meeting.end_time >= end_time),
            and_(Meeting.start_time >= start_time, Meeting.end_time <= end_time)
        )
    )
    
    if exclude_meeting_id:
        query = query.filter(Meeting.id != exclude_meeting_id)
    conflicting_meeting = query.first()
    return conflicting_meeting is not None

def get_meetings_in_time_range(db: Session, team_id: int, start_time: datetime, end_time: datetime) -> list[Meeting]:
    """Получить все встречи команды в указанном временном диапазоне"""
    return db.query(Meeting).filter(
        Meeting.team_id == team_id,
        or_(
            and_(Meeting.start_time <= start_time, Meeting.end_time > start_time),
            and_(Meeting.start_time < end_time, Meeting.end_time >= end_time),
            and_(Meeting.start_time >= start_time, Meeting.end_time <= end_time)
        )
    ).all()

def get_meeting_with_details(db: Session, meeting_id: int) -> dict:
    """Получить встречу с деталями (организатор, команда)"""
    meeting = get_meeting(db, meeting_id)
    if not meeting:
        return {}
    
    from app.crud.user import get_user_by_id
    from app.crud.team import get_team
    
    organizer = get_user_by_id(db, meeting.organizer_id)
    team = get_team(db, meeting.team_id)
    
    return {
        "meeting": meeting,
        "organizer_name": organizer.full_name if organizer else None,
        "team_name": team.name if team else None
    }
    