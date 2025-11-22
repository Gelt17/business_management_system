from fastapi import Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.backend import get_current_active_user
from app.database import get_db
from app.models import User
from app.schemas.task import TaskCreate
from app.services.task_service import TaskService

async def get_task_with_access(task_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """
    Зависимость для получения задачи с проверкой доступа
    """
    
    return TaskService.validate_task_access(db, task_id, current_user.id)

async def get_task_with_modification_access(task_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """
    Зависимость для получения задачи с проверкой прав на изменение
    """
    return TaskService.validate_task_modification(db, task_id, current_user.id)

async def get_task_with_deletion_access(task_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """
    Зависимость для получения задачи с проверкой прав на удаление
    """
    return TaskService.validate_task_deletion(db, task_id, current_user.id)

async def can_create_tasks_in_team(task_create: TaskCreate = Body(...), current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """
    Зависимость для проверки прав на создание задач в команде
    """
    from app.crud.team import is_team_manager_or_admin, get_team_members
    team_id = task_create.team_id
    
    team_members = get_team_members(db, team_id)
    if not any(member.id == current_user.id for member in team_members):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a member of this team")
    
    if not is_team_manager_or_admin(db, team_id, current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team managers and admins can create tasks")
    return True

async def can_reassign_tasks_in_team(team_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """
    Зависимость для проверки прав на переназначение задач в команде
    """
    from app.crud.team import is_team_manager_or_admin
    
    if not is_team_manager_or_admin(db, team_id, current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team managers and admins can reassign tasks")
    return True

