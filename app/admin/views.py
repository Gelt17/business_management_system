from sqladmin import ModelView
from app.models import User, Team, Task, Meeting, Evaluation, UserTeam
from app.models.user import UserRole
from app.models.user_team import TeamRole
from app.models.task import TaskStatus

class UserAdmin(ModelView, model=User):
    name = "User"
    name_plural = "Users"
    icon = "fa-solid fa-user"
    
    column_list = [User.id, User.email, User.full_name, User.role, User.is_active]
    column_searchable_list = [User.email, User.full_name]
    column_sortable_list = [User.id, User.email, User.created_at]
    
    form_columns = [User.email, User.full_name, User.role, User.is_active]
    form_choices = {
        "role": [
            (UserRole.USER.value, "User"),
            (UserRole.MANAGER.value, "Manager"),
            (UserRole.ADMIN.value, "Admin")
        ]
    }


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
    
    form_columns = [Task.title, Task.description, Task.status, Task.creator_id, Task.assignee_id, Task.team_id, Task.deadline]
    form_choices = {
        "status": [
            (TaskStatus.OPEN.value, "Open"),
            (TaskStatus.IN_PROGRESS.value, "In Progress"),
            (TaskStatus.COMPLETED.value, "Completed"),
            (TaskStatus.CANCELLED.value, "Cancelled")
        ]
    }


class MeetingAdmin(ModelView, model=Meeting):
    name = "Meeting"
    name_plural = "Meetings"
    icon = "fa-solid fa-calendar"
    
    column_list = [Meeting.id, Meeting.title, Meeting.start_time, Meeting.end_time, Meeting.organizer_id, Meeting.team_id]
    column_searchable_list =[Meeting.title]
    column_sortable_list = [Meeting.id, Meeting.title, Meeting.start_time]
    
    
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