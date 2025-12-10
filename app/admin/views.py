from typing import List, Type
from sqladmin import ModelView
from datetime import datetime
from fastapi import HTTPException, Request
from sqlalchemy.exc import IntegrityError
from wtforms import Form, PasswordField
from wtforms.validators import DataRequired, Length, Optional
from fastapi import Request, HTTPException
from sqladmin import ModelView
from datetime import datetime
from app.models.task import TaskStatus

from app.models import User, Team, Task, Meeting, Evaluation, UserTeam
from app.models.user_team import TeamRole
from app.models.task import TaskStatus
from app.utils.security import get_password_hash

class UserAdmin(ModelView, model=User):
    name = "User"
    name_plural = "Users"
    icon = "fa-solid fa-user"
    
    column_list = [User.id, User.email, User.full_name, User.role, User.is_active]
    column_searchable_list = [User.email, User.full_name]
    column_sortable_list = [User.id, User.email, User.created_at]
    
    form_excluded_columns = [User.hashed_password]
    
    async def on_model_change(self, data: dict, model: User, is_created: bool, request: Request) -> None:
        """
        Обработка создания/обновления пользователя
        """
        if is_created and not model.hashed_password:
            model.hashed_password = get_password_hash("DefaultPassword123")
            print("DEBUG: Set default password for new user")
        
        if 'email' in data and data['email']:
            model.email = data['email'].lower()
        
        await super().on_model_change(data, model, is_created, request)


class TeamAdmin(ModelView, model=Team):
    name = "Team"
    name_plural = "Teams"
    icon = "fa-solid fa-users"
    
    column_list = [Team.id, Team.name, Team.description, Team.created_by, Team.created_at]
    column_searchable_list = [Team.name]
    column_sortable_list = [Team.id, Team.name, Team.created_at]


class TaskAdmin(ModelView, model=Task):
    name = "Task"
    name_plural = "Tasks"
    icon = "fa-solid fa-tasks"
    
    column_list = [Task.id, Task.title, Task.status, Task.creator_id, Task.assignee_id, Task.team_id, Task.deadline]
    column_searchable_list = [Task.title]
    column_sortable_list = [Task.id, Task.title, Task.deadline]
    
    form_excluded_columns = [Task.created_at, Task.updated_at, Task.evaluations]
    
    form_choices = {
        "status": [
            (TaskStatus.OPEN.value, "Open"),
            (TaskStatus.IN_PROGRESS.value, "In Progress"),
            (TaskStatus.COMPLETED.value, "Completed"),
            (TaskStatus.CANCELLED.value, "Cancelled")
        ]
    }
    
    async def on_model_change(self, data: dict, model: Task, is_created: bool, request: Request) -> None:
        """
        Валидация перед сохранением задачи
        """
        
        # Минимальная валидация
        if 'assignee' not in data and 'assignee_id' not in data:
            raise HTTPException(400, "Необходимо указать исполнителя задачи")
        
        if 'team' not in data and 'team_id' not in data:
            raise HTTPException(400, "Необходимо указать команду")
        
        # Если нет creator_id при создании, устанавливаем дефолтного
        if is_created and ('creator' not in data and 'creator_id' not in data):
            data['creator_id'] = 1  # ID первого пользователя
        
        await super().on_model_change(data, model, is_created, request)

class MeetingAdmin(ModelView, model=Meeting):
    name = "Meeting"
    name_plural = "Meetings"
    icon = "fa-solid fa-calendar"
    
    column_list = [Meeting.id, Meeting.title, Meeting.start_time, Meeting.end_time, Meeting.organizer_id, Meeting.team_id]
    column_searchable_list =[Meeting.title]
    column_sortable_list = [Meeting.id, Meeting.title, Meeting.start_time]
    
    form_columns = [Meeting.title, Meeting.description, Meeting.start_time, Meeting.end_time]
    
    
    async def on_model_change(self, data: dict, model: Meeting, is_created: bool, request: Request) -> None:
        """
        Валидация перед сохранением модели
        """

        for key, value in data.items():
            if hasattr(model, key):
                setattr(model, key, value)

        if is_created:
            from app.database import SessionLocal
            from app.models import User, Team
            
            db = SessionLocal()
            try:
                if not model.organizer_id:
                    admin_user = db.query(User).filter(User.role == "admin").first()
                    if not admin_user:
                        admin_user = db.query(User).first()
                    if admin_user:
                        model.organizer_id = admin_user.id
                
                if not model.team_id:
                    first_team = db.query(Team).first()
                    if first_team:
                        model.team_id = first_team.id
            finally:
                db.close()
        
        await super().on_model_change(data, model, is_created, request)
        
        if model.start_time and model.end_time:
            if model.end_time <= model.start_time:
                raise HTTPException(
                    status_code=400,
                    detail="Время окончания должно быть позже времени начала"
                )
                
        if is_created and model.start_time and model.start_time < datetime.now():
            raise HTTPException(
                status_code=400,
                detail="Встреча не может быть запланирована в прошлом"
            )
        
    
    def handle_exception(self, exc: Exception) -> str:
        if isinstance(exc, Exception):
            return str(exc)
        return super().handle_exception(exc)
    
    
class EvaluationAdmin(ModelView, model=Evaluation):
    name = "Evaluation"
    name_plural = "Evaluations"
    icon = "fa-solid fa-star"
    
    column_list = [Evaluation.id, Evaluation.score, Evaluation.task_id, Evaluation.evaluator_id, Evaluation.created_at]
    column_sortable_list = [Evaluation.id, Evaluation.score, Evaluation.created_at]


class UserTeamAdmin(ModelView, model=UserTeam):
    name="User Team"
    name_plural = "User Teams"
    icon = "fa-solid fa-user-plus"
    
    column_list = [UserTeam.user_id, UserTeam.team_id, UserTeam.role, UserTeam.joined_at]
    form_choices = {
        "role": [
            (TeamRole.MEMBER.value, "Member"),
            (TeamRole.MANAGER.value, "Manager"),
            (TeamRole.ADMIN.value, "Admin")
        ]
    }