from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional

class NotificationService:
    """Сервис для управления уведомлениями"""
    
    @staticmethod
    def create_meeting_notification(db: Session, meeting_id: int, organizer_id: int, participant_ids: list[int]) -> None:
        """
        Создание уведомлений о встрече
        """
        from app.crud.meeting import get_meeting
        from app.crud.user import get_user_by_id
        
        meeting = get_meeting(db, meeting_id)
        organizer = get_user_by_id(db, organizer_id)
        
        if not not meeting or not organizer:
            return 
        
        print(f"📅 Создана встреча: '{meeting.title}'") # type: ignore
        print(f"   Организатор: {organizer.full_name}")
        print(f"   Время: {meeting.start_time} - {meeting.end_time}") # type: ignore
        print(f"   Участники: {len(participant_ids)} человек")
        
    @staticmethod
    def create_meeting_reminder(db: Session, meeting_id: int) -> None:
            """
            Создание напоминания о встрече (за 1 час до начала)
            """

            from app.crud.meeting import get_meeting
            
            meeting = get_meeting(db, meeting_id)
            
            if not meeting:
                return 
            
            time_until_meeting = meeting.start_time - datetime.now()
            if timedelta(hours=0) < time_until_meeting <= timedelta(hours=1):
                print(f"🔔 Напоминание: встреча '{meeting.title}' через 1 час")
                print(f"   Время: {meeting.start_time}")
            