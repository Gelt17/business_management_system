from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from datetime import date, datetime, timedelta
from typing import Optional

from app.crud.meeting import create_meeting, get_meeting, get_meetings_by_team, get_meetings_by_organizer, get_user_meetings, update_meeting, delete_meeting, check_time_conflict, get_meetings_in_time_range, get_meeting_with_details
from app.crud.team import get_team_members, is_team_manager_or_admin
from app.models.meeting import Meeting
from app.schemas.meeting import MeetingCreate, MeetingUpdate

class MeetingService:
    """Сервис для бизнес-логики встреч"""
    
    @staticmethod
    def validate_meeting_creation(db: Session, meeting_data: MeetingCreate, organizer_id: int) -> bool:
        """
        Валидация создания встречи
        """
        
        team_members = get_team_members(db, meeting_data.team_id)
        if not any(member.id == organizer_id for member in team_members):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this team"
            )
        if meeting_data.end_time <= meeting_data.start_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="End time must be after start time"
            )
        
        if meeting_data.start_time < datetime.now():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Meeting cannot be scheduled in the past"
            )
        conflicting_meetings = get_meetings_in_time_range(
            db, meeting_data.team_id, meeting_data.start_time, meeting_data.end_time
        )
        
        if conflicting_meetings:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="There is already a meeting scheduled at this time"
            )
        if check_time_conflict(db, organizer_id, meeting_data.start_time, meeting_data.end_time):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You have another meeting at this time"
            )
        return True
    
    @staticmethod
    def validate_meeting_access(db: Session, meeting_id: int, user_id: int) -> Meeting:
        """
        Валидация доступа к встрече
        """
        meeting = get_meeting(db, meeting_id)
        if not meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        team_members = get_team_members(db, meeting.team_id)
        if not any(member.id == user_id for member in team_members):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this meeting's team"
            )
        return meeting
    
    @staticmethod
    def validate_meeting_modification(db: Session, meeting_id: int, user_id: int) -> Meeting:
        """
        Валидация прав на изменение встречи
        """
        meeting = MeetingService.validate_meeting_access(db, meeting_id, user_id)
        
        if meeting.organizer_id != user_id and not is_team_manager_or_admin(db, meeting.team_id, user_id): # type: ignore
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only meeting organizer or team manager/admin can modify meeting"
            )
        return meeting
    
    @staticmethod
    def validate_meeting_deletion(db: Session, meeting_id: int, user_id: int) -> Meeting:
        """
        Валидация прав на удаление встречи
        """
        
        return MeetingService.validate_meeting_modification(db, meeting_id, user_id)
    
    @staticmethod
    def get_meeting_with_details(db: Session, meeting_id: int, user_id: int) -> dict:
        """
        Получить встречу с деталями
        """
        MeetingService.validate_meeting_access(db, meeting_id, user_id)
        return get_meeting_with_details(db, meeting_id)
    
    @staticmethod
    def get_user_upcoming_meetings(db: Session, user_id: int, days: int = 7) -> list[Meeting]:
        """
        Получить предстоящие встречи пользователя
        """
        
        from datetime import datetime
        
        start_date = datetime.now()
        end_date = start_date + timedelta(days=days)
        
        meetings = get_user_meetings(db, user_id)
        upcoming_meetings =[
            meeting for meeting in meetings if meeting.start_time >= start_date and meeting.start_time <= end_date
        ]
        
        return sorted(upcoming_meetings, key=lambda x: x.start_time)
    
    @staticmethod
    def check_team_availability(db: Session, team_id: int, start_time: datetime, end_time: datetime, exclude_meeting_id: Optional[int] = None) -> bool:
        """
        Проверить доступность команды для встречи
        """
        
        query = db.query(Meeting).filter(
            Meeting.team_id == team_id,
            or_(
                and_(Meeting.start_time <= start_time, Meeting.end_time > start_time),
                and_(Meeting.start_time < end_time, Meeting.end_time >= end_time),
                and_(Meeting.start_time >= start_time, Meeting.end_time <= end_time)
            )
        )
    
        if exclude_meeting_id:
            query = query.filter(Meeting.id != exclude_meeting_id)
        conflicting_meeting = query.first()
        return conflicting_meeting is None
    
    @staticmethod
    def get_team_schedule(db: Session, team_id: int, date: datetime) -> list[Meeting]:
        """
        Получить расписание команды на определенную дату
        """
        
        start_of_day = datetime(date.year, date.month, date.day, 0, 0, 0)
        end_of_day = datetime(date.year, date.month, date.day , 23, 59, 59)
        
        return db.query(Meeting).filter(
            Meeting.team_id == team_id,
            Meeting.start_time >= start_of_day,
            Meeting.start_time <= end_of_day
        ).order_by(Meeting.start_time).all()

    @staticmethod
    def validate_participants_availability(
        db: Session, 
        participant_ids: list[int], 
        start_time: datetime,
        end_time: datetime,
        exclude_meeting_id: Optional[int] = None
    ) -> dict:
        """
        Проверка доступности участников встречи
        Возвращает словарь с доступными и занятыми участниками
        """
        from app.crud.meeting import check_time_conflict
        
        available_users = []
        busy_users = []
        
        for user_id in participant_ids:
            is_busy = check_time_conflict(db, user_id, start_time, end_time, exclude_meeting_id)
            if is_busy:
                from app.crud.user import get_user_by_id
                user = get_user_by_id(db, user_id)
                busy_users.append({
                    "id": user_id,
                    "name": user.full_name if user else f"User {user_id}",
                    "email": user.email if user else ""
                })
            else:
                from app.crud.user import get_user_by_id
                user = get_user_by_id(db, user_id)
                available_users.append({
                    "id": user_id,
                    "name": user.full_name if user else f"User {user_id}",
                    "email": user.email if user else ""
                })
        return {
            "available": available_users,
        "busy": busy_users,
        "all_available": len(busy_users) == 0
        }
    
    @staticmethod
    def create_meeting_with_notifications(db: Session, meeting_create: MeetingCreate, organizer_id: int) -> Meeting:
        """
        Создать встречу с уведомлениями
        """
        try:
            from app.services.notification_service import NotificationService
            from app.crud.meeting import create_meeting
            from app.crud.team import get_team_members
            
            meeting = create_meeting(db, meeting_create, organizer_id)
            
            # Получаем участников команды (кроме организатора)
            team_members = get_team_members(db, meeting_create.team_id)
            participant_ids = [member.id for member in team_members if member.id != organizer_id]
            
            # Создаем уведомления
            NotificationService.create_meeting_notification(db, meeting.id, organizer_id, participant_ids)
            
            return meeting
        except Exception as e:
            # Если есть ошибки с уведомлениями, все равно создаем встречу
            from app.crud.meeting import create_meeting
            print(f"Warning: Notification service error: {e}")
            return create_meeting(db, meeting_create, organizer_id)
    
    @staticmethod
    def get_user_busy_slots(db: Session, user_id: int, start_time: date, end_date: date) -> list[dict]:
        """
        Получить занятые слоты пользователя за период
        """
        
        from app.crud.meeting import get_user_meetings
        
        meetings = get_user_meetings(db, user_id, 0, 1000)
        busy_slots = []
        
        for meeting in meetings:
            if start_time <= meeting.start_time.date() <= end_date:
                busy_slots.append({
                    "id": meeting.id,
                "title": meeting.title,
                "start_time": meeting.start_time,
                "end_time": meeting.end_time,
                "type": "meeting"
                })
        return busy_slots
    
    @staticmethod
    def find_available_time_slot(db: Session, team_id: int, duration_hours: int, search_date: date) -> Optional[dict]:
        """
        Найти доступный временной слот для команды
        """
        
        from datetime import datetime, timedelta
        
        start_times = [
            datetime(search_date.year, search_date.month, search_date.day, 9, 0, 0),
            datetime(search_date.year, search_date.month, search_date.day, 11, 0, 0),
            datetime(search_date.year, search_date.month, search_date.day, 14, 0, 0),
            datetime(search_date.year, search_date.month, search_date.day, 16, 0, 0)
        ]
        
        for start_time in start_times:
            end_time = start_time + timedelta(hours=duration_hours)
            is_available = MeetingService.check_team_availability(db, team_id, start_time, end_time)
            
            if is_available:
                return {
                    "start_time": start_time,
                    "end_time": end_time,
                    "duration_hours": duration_hours
                }
        return None