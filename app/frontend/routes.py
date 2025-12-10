from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse  # Добавьте JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.database import get_db
from app.models import User, Task, Meeting, Team, Evaluation
from app.crud.task import get_user_tasks
from app.crud.meeting import get_user_meetings
from app.crud.team import get_user_teams
from app.crud.evaluation import get_user_evaluations
from app.crud.user import get_user_by_email

router = APIRouter()
templates = Jinja2Templates(directory="app/frontend/templates")

def get_mock_user(db: Session):
    """Получить mock пользователя для тестирования"""
    return get_user_by_email(db, "test@example.com")

@router.get("/", response_class=HTMLResponse)
async def home(request: Request, db: Session = Depends(get_db)):
    """Главная страница - сразу показываем дашборд"""
    return RedirectResponse(url="/dashboard")

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    db: Session = Depends(get_db)
):
    """Дашборд пользователя - временно без аутентификации"""
    
    # Получаем тестового пользователя
    current_user = get_mock_user(db)
    if not current_user:
        return HTMLResponse("Тестовый пользователь не найден. Запустите скрипт создания тестовых данных.", status_code=500)
    
    # Получаем статистику
    user_tasks = get_user_tasks(db, current_user.id, 0, 1000)
    user_teams = get_user_teams(db, current_user.id)
    user_meetings = get_user_meetings(db, current_user.id, 0, 1000)
    user_evaluations = get_user_evaluations(db, current_user.id, 0, 1000)
    
    # Рассчитываем статистику
    stats = {
        "task_count": len(user_tasks),
        "team_count": len(user_teams),
        "meeting_count": len(user_meetings),
        "evaluation_avg": round(
            sum(eval_obj.score for eval_obj in user_evaluations) / len(user_evaluations), 2
        ) if user_evaluations else 0
    }
    
    # Предстоящие задачи (на ближайшую неделю)
    upcoming_tasks = [
        task for task in user_tasks 
        if task.deadline and task.deadline <= datetime.now() + timedelta(days=7)
    ][:5]
    
    # Ближайшие встречи (на ближайшую неделю)
    upcoming_meetings = [
        meeting for meeting in user_meetings
        if meeting.start_time <= datetime.now() + timedelta(days=7)
    ][:5]
    
    print(f"📊 Dashboard data: {stats}")  # ДЛЯ ОТЛАДКИ
    print(f"👤 Current user: {current_user.email}")  # ДЛЯ ОТЛАДКИ
    
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "current_user": current_user,
            "stats": stats,
            "upcoming_tasks": upcoming_tasks,
            "upcoming_meetings": upcoming_meetings
        }
    )

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Страница входа - временно редирект на дашборд"""
    return RedirectResponse(url="/dashboard")

@router.get("/tasks", response_class=HTMLResponse)
async def tasks_page(
    request: Request,
    db: Session = Depends(get_db)
):
    """Страница задач"""
    current_user = get_mock_user(db)
    if not current_user:
        return HTMLResponse("Тестовый пользователь не найден", status_code=500)
        
    user_tasks = get_user_tasks(db, current_user.id, 0, 100)
    
    return templates.TemplateResponse(
        "tasks.html",  # ИЗМЕНЕНО: используем простой шаблон
        {
            "request": request,
            "current_user": current_user,
            "tasks": user_tasks,
        }
    )

@router.get("/teams", response_class=HTMLResponse)
async def teams_page(
    request: Request,
    db: Session = Depends(get_db)
):
    """Страница команд"""
    current_user = get_mock_user(db)
    if not current_user:
        return HTMLResponse("Тестовый пользователь не найден", status_code=500)
        
    user_teams = get_user_teams(db, current_user.id)
    
    return templates.TemplateResponse(
        "teams.html",
        {
            "request": request,
            "current_user": current_user,
            "teams": user_teams
        }
    )

@router.get("/meetings", response_class=HTMLResponse)
async def meetings_page(
    request: Request,
    db: Session = Depends(get_db)
):
    """Страница встреч"""
    current_user = get_mock_user(db)
    if not current_user:
        return HTMLResponse("Тестовый пользователь не найден", status_code=500)
        
    user_meetings = get_user_meetings(db, current_user.id, 0, 100)
    
    return templates.TemplateResponse(
        "meetings.html",
        {
            "request": request,
            "current_user": current_user,
            "meetings": user_meetings
        }
    )

@router.get("/calendar", response_class=HTMLResponse)
async def calendar_page(
    request: Request,
    db: Session = Depends(get_db)
):
    """Страница календаря"""
    current_user = get_mock_user(db)
    if not current_user:
        return HTMLResponse("Тестовый пользователь не найден", status_code=500)
        
    return templates.TemplateResponse(
        "calendar.html",
        {
            "request": request,
            "current_user": current_user
        }
    )

@router.get("/calendar/events")
def get_calendar_events_api(
    start: str,
    end: str,
    db: Session = Depends(get_db)
):
    """API endpoint для получения событий календаря (используется фронтендом)"""
    
    # Получаем пользователя
    current_user = get_mock_user(db)
    if not current_user:
        return JSONResponse({"error": "Пользователь не найден"}, status_code=404)
    
    # Преобразуем строки в даты
    try:
        start_date = datetime.fromisoformat(start.replace('Z', '+00:00')).date()
        end_date = datetime.fromisoformat(end.replace('Z', '+00:00')).date()
    except ValueError:
        # Пробуем другой формат
        try:
            start_date = datetime.strptime(start.split('T')[0], "%Y-%m-%d").date()
            end_date = datetime.strptime(end.split('T')[0], "%Y-%m-%d").date()
        except:
            return JSONResponse({"error": "Неверный формат даты"}, status_code=400)
    
    # Получаем задачи пользователя
    tasks = get_user_tasks(db, current_user.id, 0, 1000)
    
    # Получаем встречи пользователя
    meetings = get_user_meetings(db, current_user.id, 0, 1000)
    
    events = []
    
    # Добавляем задачи
    for task in tasks:
        if task.deadline:
            deadline = task.deadline
            if start_date <= deadline.date() <= end_date:
                events.append({
                    "id": f"task_{task.id}",
                    "title": task.title,
                    "start": deadline.isoformat(),
                    "end": (deadline + timedelta(hours=1)).isoformat(),
                    "color": "#3498db",
                    "type": "task",
                    "status": task.status.value,
                    "description": task.description or ""
                })
    
    # Добавляем встречи
    for meeting in meetings:
        if start_date <= meeting.start_time.date() <= end_date:
            events.append({
                "id": f"meeting_{meeting.id}",
                "title": meeting.title,
                "start": meeting.start_time.isoformat(),
                "end": meeting.end_time.isoformat(),
                "color": "#e74c3c",
                "type": "meeting",
                "description": meeting.description or ""
            })
    
    return events

@router.get("/logout", response_class=HTMLResponse)
async def logout():
    """Выход из системы - временно редирект на дашборд"""
    return RedirectResponse(url="/dashboard")