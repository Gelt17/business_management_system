from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from sqlalchemy import and_

from app.models import Task, Team
from app.models.user_team import UserTeam
from app.schemas.task import TaskCreate, TaskUpdate, TaskStatus
from app.crud.team import is_team_manager_or_admin

def create_task(db: Session, task_create: TaskCreate, creator_id: int) -> Task:
    """Создать новую задачу"""
    try:
        db_task = Task(
            title=task_create.title,
            description=task_create.description,
            status=task_create.status,
            deadline=task_create.deadline,
            creator_id=creator_id,
            assignee_id=task_create.assignee_id,
            team_id=task_create.team_id
        )
        db.add(db_task)
        db.commit()
        db.refresh(db_task)
        return db_task
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def get_task(db: Session, task_id: int) -> Optional[Task]:
    """Получить задачу по ID"""
    
    return db.query(Task).filter(Task.id == task_id).first()

def get_tasks_by_team(db: Session, team_id: int, skip: int = 0, limit: int = 100) -> list[Task]:
    """Получить все задачи команды"""
    
    return db. query(Task).filter(Task.team_id == team_id).offset(skip).limit(limit).all()

def get_tasks_by_assignee(db: Session, assignee_id: int, skip: int = 0, limit: int = 100) -> list[Task]:
    """Получить задачи назначенные на пользователя"""
    
    return db.query(Task).filter(Task.assignee_id == assignee_id).offset(skip).limit(limit).all()

def get_tasks_by_creator(db: Session, creator_id: int, skip: int = 0, limit: int = 100) -> list[Task]:
    """Получить задачи созданные пользователем"""
    
    return db.query(Task).filter(Task.creator_id == creator_id).offset(skip).limit(limit).all()

def get_user_tasks(db: Session, user_id: int, skip: int = 0, limit: int = 100) -> list[Task]:
    """Получить все задачи пользователя (где он участник команды)"""
    
    # Сначала получаем ID команд, в которых состоит пользователь
    team_ids = db.query(UserTeam.team_id).filter(UserTeam.user_id == user_id).subquery()
    
    # Затем получаем задачи из этих команд
    return db.query(Task).filter(Task.team_id.in_(team_ids)).offset(skip).limit(limit).all()

def update_task(db: Session, task_id: int, task_update: TaskUpdate) -> Optional[Task]:
    """Обновить задачу"""
    try:
        task = get_task(db, task_id)
        if not task:
            return None
        
        update_data = task_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(task, field, value)
        
        db.commit()
        db.refresh(task)
        return task
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def delete_task(db: Session, task_id: int) -> bool:
    """Удалить задачу"""
    
    task = get_task(db, task_id)
    if not task:
        return False
    db.delete(task)
    db.commit()
    return True

def change_task_status(db: Session, task_id: int, status: TaskStatus) -> Optional[Task]:
    """Изменить статус задачи"""
    try:
        task = get_task(db, task_id)
        if not task:
            return None
            
        task.status = status
        db.commit()
        db.refresh(task)
        return task
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def reassign_task(db: Session, task_id: int, new_assignee_id: int) -> Optional[Task]:
    """Переназначить задачу другому пользователю"""
    try:
        task = get_task(db, task_id)
        if not task:
            return None
        
        task.assignee_id = new_assignee_id
        db.commit()
        db.refresh(task)
        return task
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def get_tasks_with_filters(
    db: Session,
    team_id: Optional[int] = None,
    assignee_id: Optional[int] = None,
    creator_id: Optional[int] = None,
    status: Optional[TaskStatus] = None,
    skip: int = 0,
    limit: int = 100
) -> list[Task]:
    """Получить задачи с фильтрами"""
    query = db.query(Task)
    
    if team_id:
        query = query.filter(Task.team_id == team_id)
    
    if assignee_id:
        query = query.filter(Task.assignee_id == assignee_id)
    
    if creator_id:
        query = query.filter(Task.creator_id == creator_id)
    
    if status:
        query = query.filter(Task.status == status)
    
    return query.offset(skip).limit(limit).all()

def can_user_modify_task(db: Session, task_id: int, user_id: int) -> bool:
    """Проверить, может ли пользователь изменять задачу"""
    
    task = get_task(db, task_id)
    if not task:
        return False
    
    if task.creator_id == user_id:
        return True
    
    if task.assignee_id == user_id:
        return True
    
    if is_team_manager_or_admin(db, task.team_id, user_id):
        return True
    
    return False

def can_user_delete_task(db: Session, task_id: int, user_id: int) -> bool:
    """Проверить, может ли пользователь удалить задачу"""
    
    task = get_task(db, task_id)
    
    if not task:
        return False
    if task.creator_id == user_id:
        return True
    
    from app.crud.team import is_team_admin
    if is_team_admin(db, task.team_id, user_id):
        return True
    
    return False

def get_task_statistics(db: Session, team_id: int) -> dict:
    """Получить статистику по задачам команды"""
    
    total_tasks = db.query(Task).filter(Task.team_id == team_id).count()
    open_tasks = db.query(Task).filter(and_(Task.team_id == team_id, Task.status == TaskStatus.OPEN)).count()
    in_progress_tasks = db.query(Task).filter(and_(Task.team_id == team_id, Task.status == TaskStatus.IN_PROGRESS)).count()
    completed_tasks = db.query(Task).filter(and_(Task.team_id == team_id, Task.status == TaskStatus.COMPLETED)).count()
    
    return {
        "total": total_tasks,
        "open": open_tasks,
        "in_progress": in_progress_tasks,
        "completed": completed_tasks,
        "completion_rate": (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    }