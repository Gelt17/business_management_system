from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, date

from app.auth.backend import get_current_active_user
from app.crud.meeting import create_meeting, get_meeting, get_meetings_by_team, get_meetings_by_organizer, get_user_meetings, update_meeting, delete_meeting, get_meetings_in_time_range
from app.crud.team import get_team_members
from app.database import get_db
from app.models import User
from app.schemas.meeting import MeetingCreate, MeetingResponse, MeetingUpdate, MeetingWithParticipantsResponse, TimeSlot
from app.services.meeting_service import MeetingService

router = APIRouter(prefix="/meetings", tags=["meetings"])

@router.post("/", response_model=MeetingResponse)
def create_new_meeting(
    meeting_create: MeetingCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Создать новую встречу"""

    MeetingService.validate_meeting_creation(db, meeting_create, current_user.id)
    return MeetingService.create_meeting_with_notifications(db, meeting_create, current_user.id)


@router.get("/", response_model=list[MeetingResponse])
def get_my_meetings(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Получить все мои встречи"""
    
    return get_user_meetings(db, current_user.id, skip, limit)

@router.get("/upcoming", response_model=list[MeetingResponse])
def get_upcoming_meetings(
    days: int = Query(7, ge=1, le=30),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получить предстоящие встречи"""
    return MeetingService.get_user_upcoming_meetings(db, current_user.id, days)

@router.get("/team/{team_id}", response_model=list[MeetingResponse])
def get_team_meetings(
    team_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Получить все встречи команды"""
    
    team_members = get_team_members(db, team_id)
    if not any(member.id == current_user.id for member in team_members):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )
    
    return get_meetings_by_team(db, team_id, skip, limit)



@router.get("/organized", response_model=list[MeetingResponse])
def get_meetings_organized_by_me(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Получить встречи, которые я организовал"""
    return get_meetings_by_organizer(db, current_user.id, skip, limit)

@router.get("/{meeting_id}", response_model=MeetingWithParticipantsResponse)
def get_meeting_by_id(
    meeting_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получить встречу по ID с деталями"""
    
    details = MeetingService.get_meeting_with_details(db, meeting_id, current_user.id)
    
    meeting = details["meeting"]
    return MeetingWithParticipantsResponse(
        id=meeting.id,
        title=meeting.title,
        description=meeting.description,
        start_time=meeting.start_time,
        end_time=meeting.end_time,
        organizer_id=meeting.organizer_id,
        team_id=meeting.team_id,
        created_at=meeting.created_at,
        organizer_name=details["organizer_name"],
        team_name=details["team_name"],
        participants=[]
    )

@router.put("/{meeting_id}", response_model=MeetingResponse)
def update_meeting_info(
    meeting_id: int,
    meeting_update: MeetingUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Обновить встречу"""
    
    MeetingService.validate_meeting_modification(db, meeting_id, current_user.id)
    
    updated_meeting = update_meeting(db, meeting_id, meeting_update)
    
    if not updated_meeting:
        raise HTTPException(
            status_code= status.HTTP_404_NOT_FOUND,
            detail="Meeting not found"
        )
    return updated_meeting

@router.delete("/{meeting_id}")
def delete_meeting_by_id(
    meeting_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Удалить встречу"""
    
    MeetingService.validate_meeting_deletion(db, meeting_id, current_user.id)
    
    success = delete_meeting(db, meeting_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meeting not found"
        )
    return {"message": "Meeting deleted successfully", "meeting_id": meeting_id}

@router.get("/team/{team_id}/schedule")
def get_team_schedule(
    team_id: int,
    date: date = Query(..., description="Date in YYYY-MM-DD format"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получить расписание команды на определенную дату"""
    
    team_members = get_team_members(db, team_id)
    if not any(member.id == current_user.id for member in team_members):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )
    schedule_date = datetime(date.year, date.month, date.day)
    return MeetingService.get_team_schedule(db, team_id, schedule_date)

@router.post("/team/{team_id}/check-availability")
def check_team_availability(
    team_id: int,
    time_slot: TimeSlot,
    exclude_meeting_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Проверить доступность команды для встречи"""
    
    team_members = get_team_members(db, team_id)
    if not any (member.id == current_user.id for member in team_members):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )
    is_available = MeetingService.check_team_availability(
        db, team_id, time_slot.start_time, time_slot.end_time, exclude_meeting_id
    )
    
    return {
        "available": is_available,
        "team_id": team_id,
        "start_time": time_slot.start_time,
        "end_time": time_slot.end_time
    }
    
@router.get("/user/{user_id}/busy-slots")
async def get_user_busy_slots(
    user_id: int,
    start_date: date = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: date = Query(..., description="End date in YYYY-MM-DD format"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получить занятые слоты пользователя"""
    
    # Проверяем права доступа
    if user_id != current_user.id:
        from app.dependencies.auth import get_current_manager
        await get_current_manager(current_user)
    
    busy_slots = MeetingService.get_user_busy_slots(db, user_id, start_date, end_date)
    return busy_slots

@router.get("/team/{team_id}/find-slot")
def find_available_time_slot(
    team_id: int,
    duration_hours: int = Query(1, ge=1, le=8, description="Duration in hours"),
    search_date: date = Query(..., description="Search date in YYYY-MM-DD format"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Найти доступный временной слот для команды"""
    
    from app.crud.team import get_team_members
    
    team_members = get_team_members(db, team_id)
    
    if not any(member.id == current_user.id for member in team_members):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )
    available_slot = MeetingService.find_available_time_slot(db, team_id, duration_hours, search_date)
    
    return {
        "available": available_slot is not None,
        "slot": available_slot
    }