from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from typing import Optional
from datetime import datetime

from app.crud.task import *
from app.crud.team import get_team_members, is_team_manager_or_admin, is_team_admin
from app.crud.user import get_user_by_id
from app.models import Task, User
from app.schemas.task import TaskCreate, TaskUpdate, TaskStatus

class TaskService:
    """Сервис для бизнес-логики задач"""
    
    @staticmethod
    def validate_task_creation(db: Session, task_data: TaskCreate, creator_id: int) -> bool:
        """
        Валидация создания задачи
        """
        
        team_members = get_team_members(db, task_data.team_id)
        creator_in_team = any(member.id == creator_id for member in team_members)
        
        if not creator_in_team:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a member of this team")
        assignee_in_team = any(member.id == task_data.assignee_id for member in team_members)
        if not assignee_in_team:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Assignee must be a member of the team")
        if not is_team_manager_or_admin(db, task_data.team_id, creator_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team managers and admins can create tasks")
        return True
    
    @staticmethod
    def validate_task_access(db: Session, task_id: int, user_id: int) -> Task:
        """
        Валидация доступа к задаче
        """
        
        task = get_task(db, task_id)
        if not task: 
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        
        team_members = get_team_members(db, task.team_id)
        user_in_team = any(member.id == user_id for member in team_members)
        
        if not user_in_team:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You don't have access to this task")
        return task
    
    @staticmethod
    def validate_task_modification(db: Session, task_id: int, user_id: int) -> Task:
        """
        Валидация прав на изменение задачи
        """
        
        task = TaskService.validate_task_access(db, task_id, user_id)
        
        if not can_user_modify_task(db, task_id, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You don't have permission to modify this task")
        return task
    
    @staticmethod
    def validate_task_deletion(db: Session, task_id: int, user_id: int) -> Task:
        """
        Валидация прав на удаление задачи
        """
        
        task = TaskService.validate_task_access(db, task_id, user_id)
        
        if not can_user_delete_task(db, task_id, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You don't have permission to delete this task")
        return task
    
    @staticmethod
    def validate_task_reassigment(db: Session, task_id: int, user_id: int, new_assignee_id: int) -> Task:
        """
        Валидация переназначения задачи
        """
        
        task = TaskService.validate_task_access(db, task_id, user_id)
        
        if not is_team_manager_or_admin(db, task.team_id, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team managers and admins can reassign tasks")
        team_members = get_team_members(db, task.team_id)
        if not any(member.id == new_assignee_id for member in team_members):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New assignee must be a member of the team")
        return task
    
    @staticmethod
    def validate_assignee_change(db: Session, task_id: int, new_assignee_id: int) -> bool:
        """
        Валидация изменения назначенного пользователя
        """
        
        task = get_task(db, task_id)
        if not task: 
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        
        team_members = get_team_members(db, task.team_id)
        if not any(member.id == new_assignee_id for member in team_members):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New assignee must be a member of the team")
        return True
    
    @staticmethod
    def get_task_with_details(db: Session, task_id: int, user_id: int) -> dict:
        """
        Получить задачу с деталями (имена создателя, назначенного и команды)
        """
        
        task = TaskService.validate_task_access(db, task_id, user_id)
        
        creator = get_user_by_id(db, task.creator_id)
        assignee = get_user_by_id(db, task.assignee_id)
        from app.crud.team import get_team
        team = get_team(db, task.team_id)
        
        return {
            "task": task,
            "creator_name": creator.full_name if creator else None,
            "assignee_name": assignee.full_name if assignee else None,
            "team_name": team.name if team else None
        }
    
    @staticmethod
    def get_user_task_statistics(db: Session, user_id: int, team_id: Optional[int] = None) -> dict:
        """
        Получить статистику задач пользователя
        """
        
        if team_id:
            team_members = get_team_members(db, team_id)
            if not any(member.id == user_id for member in team_members):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a member of this team")
            tasks = get_tasks_by_team(db, team_id)
        else:
            tasks = get_user_tasks(db, user_id)
        
        total_tasks = len(tasks)
        open_tasks = len([t for t in tasks if t.status == TaskStatus.OPEN])
        in_progress_tasks  = len([t for t in tasks if t.status == TaskStatus.IN_PROGRESS])
        completed_tasks = len([t for t in tasks if t.status == TaskStatus.COMPLETED])
        overdue_tasks = len([t for t in tasks if t.deadline and t.deadline < datetime.now() and t.status != TaskStatus.COMPLETED])
        return {
            "total": total_tasks,
            "open": open_tasks,
            "in_progress": in_progress_tasks,
            "completed": completed_tasks,
            "overdue": overdue_tasks,
            "completion_rate": (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        }
        
    @staticmethod
    def can_user_view_task(db: Session, task_id: int, user_id: int) -> bool:
        """
        Проверить, может ли пользователь просматривать задачу
        """
        
        try:
            TaskService.validate_task_access(db, task_id, user_id)
            return True
        except HTTPException as e:
            if e.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND]:
                return False
            raise
        except Exception:
            return False
    
    @staticmethod
    def get_available_assignees(db: Session, team_id: int, user_id: int) -> list[User]:
        """
        Получить список доступных назначенных для задачи
        """
        
        team_members = get_team_members(db, team_id)
        if not any(member.id == user_id for member in team_members):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a member of this team")
        return team_members
    
    @staticmethod
    def validate_task_completion(db: Session, task_id: int, user_id: int) -> Task:
        """
        Валидация завершения задачи
        """
        task = TaskService.validate_task_modification(db, task_id, user_id)
        
        if task.status == TaskStatus.COMPLETED:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Task is already completed")
        return task
    
    @staticmethod
    def validate_task_reopening(db: Session, task_id: int, user_id: int) -> Task:
        """
        Валидация повторного открытия задачи
        """
        
        task = TaskService.validate_task_modification(db, task_id, user_id)
        
        if task.status != TaskStatus.COMPLETED:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Task is not completed")
        return task
    