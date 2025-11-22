from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.auth.backend import get_current_active_user
from app.crud.task import create_task,  get_tasks_by_team, get_tasks_by_assignee, get_tasks_by_creator, get_user_tasks, update_task, delete_task, change_task_status, reassign_task, get_tasks_with_filters, get_task_statistics
from app.crud.team import get_team_members
from app.database import get_db
from app.models import User
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate, TaskWithDetailsResponse, TaskStatisticsResponse, TaskStatusUpdate, TaskReassign, TaskStatus
from app.services.task_service import TaskService
from app.dependencies import get_task_with_access, get_task_with_modification_access, get_task_with_deletion_access, can_create_tasks_in_team, can_reassign_tasks_in_team

router = APIRouter(prefix="/tasks", tags=["tasks"])

@router.post("/", response_model=TaskResponse)
def create_new_task(
    task_create: TaskCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    _: bool = Depends(can_create_tasks_in_team)
):
    """Создать новую задачу"""
    
    TaskService.validate_task_creation(db, task_create, current_user.id)
    return create_task(db, task_create, current_user.id)

@router.get("/", response_model=list[TaskResponse])
def get_my_tasks(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db), skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000)):
    """Получить все мои задачи (где я участник команды)"""
    
    return get_user_tasks(db, current_user.id, skip, limit)

@router.get("/team/{team_id}", response_model=list[TaskResponse])
def get_team_tasks(team_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db), skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000)):
    """Получить задачи команды"""
    
    team_members = get_team_members(db, team_id)
    if not any(member.id == current_user.id for member in team_members):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a member of this team")
    return get_tasks_by_team(db, team_id, skip, limit)

@router.get("/assigned", response_model=list[TaskResponse])
def get_assigned_tasks(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db), skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000)):
    """Получить задачи назначенные на меня"""
    
    return get_tasks_by_assignee(db, current_user.id, skip, limit)

@router.get("/created", response_model=list[TaskResponse])
def get_created_tasks(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db), skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000)):
    """Получить задачи созданные мной"""
    
    return get_tasks_by_creator(db, current_user.id, skip, limit)

@router.get("/filter", response_model=list[TaskResponse])
def filter_tasks(team_id: Optional[int] = Query(None), assignee_id: Optional[int] = Query(None), creator_id: Optional[int] = Query(None), statuss: Optional[TaskStatus] = Query(None), skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000), current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Фильтрация задач"""
    
    if team_id:
        team_member = get_team_members(db, team_id)
        if not any(member.id == current_user.id for member in team_member):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a member of this team")
    return get_tasks_with_filters(db, team_id, assignee_id, creator_id, statuss, skip, limit)

@router.get("/{task_id}", response_model=TaskWithDetailsResponse)
def get_task_by_id(task: Task = Depends(get_task_with_access), current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Получить задачу по ID с деталями"""
    
    details = TaskService.get_task_with_details(db, task.id, current_user.id)
    
    return TaskWithDetailsResponse(id=details["task"].id, title=details["task"].title, description=details["task"].description, status=details["task"].status, deadline=details["task"].deadline, creator_id=details["task"].creator_id, assignee_id=details["task"].assignee_id, team_id=details["task"].team_id, created_at=details["task"].created_at, updated_at=details["task"].updated_at, creator_name= details["creator_name"], assignee_name=details["assignee_name"], team_name=details["team_name"])

@router.put("/{task_id}", response_model=TaskResponse)
def update_task_info(task_id: int, task_update: TaskUpdate, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db), task: Task = Depends(get_task_with_modification_access)):
    """Обновить задачу"""
        
    if task_update.assignee_id:
        TaskService.validate_assignee_change(db, task_id, task_update.assignee_id)
    updated_task = update_task(db, task_id, task_update)
    if not updated_task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return updated_task

@router.patch("/{task_id}/status", response_model=TaskResponse)
def update_task_status(task_id: int, status_update: TaskStatusUpdate, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db), task: Task = Depends(get_task_with_modification_access)):
    """Изменить статус задачи"""
    
    if status_update.status == TaskStatus.COMPLETED:
        TaskService.validate_task_completion(db, task_id, current_user.id)
    elif status_update.status == TaskStatus.OPEN and task.status == TaskStatus.COMPLETED:
        TaskService.validate_task_reopening(db, task_id, current_user.id)
        
    updated_task = change_task_status(db, task_id, status_update.status)
    if not updated_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return updated_task

@router.patch("/{task_id}/reassign", response_model=TaskResponse)
def reassign_task_to_user(task_id: int, reassign_data: TaskReassign, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db), _: bool = Depends(can_reassign_tasks_in_team)):
    """Переназначить задачу другому пользователю"""
    
    TaskService.validate_task_reassigment(db, task_id, current_user.id, reassign_data.assignee_id)
    
    updated_task = reassign_task(db, task_id, reassign_data.assignee_id)
    if not updated_task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return updated_task

@router.delete("/{task_id}")
def delete_task_by_id(task_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db), task: Task = Depends(get_task_with_deletion_access)):
    """Удалить задачу"""
    
    success = delete_task(db, task_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    
    return {"message": "Task deleted successfully", "task_id": task_id}

@router.get("/team/{team_id}/statistics", response_model=TaskStatisticsResponse)
def get_team_task_statistics(team_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Получить статистику по задачам команды"""
    
    team_members = get_team_members(db, team_id)
    if not any(member.id == current_user.id for member in team_members):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a member of this team")
    
    statistics = get_task_statistics(db, team_id)
    return TaskStatisticsResponse(**statistics)

@router.get("/user/statistics")
def get_user_task_statistics(team_id: Optional[int] = Query(None), current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Получить статистику задач пользователя"""
    
    statistics = TaskService.get_user_task_statistics(db, current_user.id, team_id)
    return statistics

@router.get("/team/{team_id}/available-assignees")
def get_available_assignees(team_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Получить список доступных назначенных для задачи"""
    assignees = TaskService.get_available_assignees(db, team_id, current_user.id)
    
    return [
        {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name
        }
        for user in assignees
    ]