import re
from datetime import datetime, date
from typing import Optional
import email_validator
from sqlalchemy.orm import Session

from app.config import settings

class CustomValidators:
    """Класс с кастомными валидаторами для Pydantic моделей"""
    
    @staticmethod
    def validate_email(email: str) -> str:
        """Валидация email с проверкой домена"""
        
        try:
            email_validator.validate_email(email, check_deliverability=False)
            return email
        except email_validator.EmailNotValidError as e:
            raise ValueError(f"Invalid email address: {str(e)}")
    
    @staticmethod
    def validate_password(password: str) -> str:
        """
        Валидация пароля на сложность
        Требования:
        - Минимум 8 символов
        - Хотя бы одна цифра
        - Хотя бы одна буква в верхнем регистре
        - Хотя бы одна буква в нижнем регистре
        """
        
        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not re.search(r"\d", password):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[A-Z]", password):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", password):
            raise ValueError("Password must contain at least one lowercase letter")
        return password
    
    @staticmethod
    def validete_phone_number(phone: str) -> str:
        """
        Валидация номера телефона
        Поддерживает форматы: +7 XXX XXX XX XX, 8 XXX XXX XX XX, etc.
        """
        
        cleaned_phone = re.sub(r"[^d+]", "", phone)
        
        if cleaned_phone.startswith("+7"):
            if len(cleaned_phone) != 12:
                raise ValueError("Russian phone number must be 11 digits after +7")
        elif cleaned_phone.startswith('8'):
            if len(cleaned_phone) != 11:
                raise ValueError("Russian phone number must be 11 digits starting with 8")
        elif cleaned_phone.startswith('7'):
            if len(cleaned_phone) != 11:
                raise ValueError("Russian phone number must be 11 digits starting with 7")
        else:
            raise ValueError("Unsupported phone number format")
        return phone
    
    @staticmethod
    def validate_date_range(start_date: datetime, end_time: datetime) -> bool:
        """
        Проверка, что дата окончания после даты начала
        """
        
        if end_time <= start_date:
            raise ValueError("End date must be after start date")
        return True
    
    @staticmethod
    def validate_future_date(target_date: datetime) -> bool:
        """
        Проверка, что дата в будущем
        """
        
        if target_date <= datetime.now():
            raise ValueError("Date must be in the future")
        return True
    
    @staticmethod
    def validate_past_date(target_date: datetime) -> bool:
        """
        Проверка, что дата в прошлом
        """
        
        if target_date >= datetime.now():
            raise ValueError("Date must be in the past")
        return True


class BusinessValidators:
    """Валидаторы для бизнес-логики"""
    
    @staticmethod
    def validate_team_name(name: str) -> str:
        """
        Валидация названия команды
        """
        
        if len(name) < 2:
            raise ValueError("Team name must be at least 2 characters long")
        if len(name) > 100:
            raise ValueError("Team name must be less than 100 characters")
        
        if re.search(r"[!@#$%^&*()+=<>?/{}~]", name):
            raise ValueError("Team name contains invalid characters")
        return name.strip()
    
    @staticmethod
    def validate_task_title(title: str) -> str:
        """
        Валидация заголовка задачи
        """
        
        if len(title) < 3:
            raise ValueError("Task title must be at least 3 characters long")
        
        if len(title) > 200:
            raise ValueError("Task title must be less than 200 characters")
        
        return title.strip()
    
    @staticmethod
    def validate_evaluation_score(score: int) -> int:
        """
        Валидация оценки (1-5)
        """
        
        if not 1 <= score <= 5:
            raise ValueError("Evaluation score must be between 1 and 5")
        return score
    
    @staticmethod
    def validate_meeting_duration(start_time: datetime, end_time: datetime, max_hours: int = 8) -> bool:
        """
        Проверка продолжительности встречи
        """
        
        duration = end_time - start_time
        
        if duration.total_seconds() < 900:
            raise ValueError("Meeting must be at least 15 minutes long")
        
        if duration.total_seconds() > max_hours * 3600:
            raise ValueError(f"Meeting cannot be longer than {max_hours} hours")
        
        return True
    
    @staticmethod
    def validate_user_role(current_role: str, new_role: str, allowed_transitions: dict) -> bool:
        """
        Валидация изменения роли пользователя
        """
        
        if current_role == new_role:
            return True
        
        allowed_roles = allowed_transitions.get(current_role, [])
        if new_role not in allowed_roles:
            raise ValueError(f"Cannot change role from {current_role} to {new_role}")
        return True
    
    @staticmethod
    def validate_meeting_time_conflict(db: Session, team_id: int, start_time: datetime, end_time: datetime, exclude_meeting_id: Optional[int] = None) -> bool:
        """
        Проверка конфликта времени встреч
        """
        from app.crud.meeting import get_meetings_in_time_range
        
        conflicting_meetings = get_meetings_in_time_range(db, team_id, start_time, end_time)
        
        if exclude_meeting_id:
            conflicting_meetings = [m for m in conflicting_meetings if m.id != exclude_meeting_id]
        
        return len(conflicting_meetings) == 0
    
    @staticmethod
    def validate_meeting_participants_availability(db: Session, participant_ids: list[int], start_time: datetime, end_time: datetime, exclude_meeting_id: Optional[int] = None) -> bool:
        """
        Проверка доступности участников
        """
        
        from app.crud.meeting import check_time_conflict
        
        for user_id in participant_ids:
            if check_time_conflict(db, user_id, start_time, end_time, exclude_meeting_id):
                return False
        
        return True
    
        
    
    
class DataValidators:
    """Валидаторы для данных и входных параметров"""
    
    @staticmethod
    def validate_pagination_params(page: int, page_size: int) -> tuple:
        """
        Валидация параметров пагинации
        """
        
        if page < 1:
            page = 1
        
        if page_size < 1:
            page_size = settings.DEFAULT_PAGE_SIZE
        elif page_size > settings.MAX_PAGE_SIZE:
            page_size = settings.MAX_PAGE_SIZE
        
        return page, page_size
    
    @staticmethod
    def validate_search_query(query: str, min_length: int = 2) -> str:
        """
        Валидация поискового запроса
        """
        
        if len(query.strip()) < min_length:
            raise ValueError(f"Search query must be at least {min_length} characters long")
        
        if re.search(r"[<>{}[\]\\]", query):
            raise ValueError("Search query contains invalid characters")
        
        return query.strip()
    
    @staticmethod
    def validate_date_format(date_string: str, format: str = "%Y-%m-%d") -> bool:
        """
        Проверка формата даты
        """
        
        try:
            datetime.strptime(date_string, format)
            return True
        except ValueError:
            raise ValueError("Date must be in format {format}")
    
    @staticmethod
    def validate_time_period(start_date: date, end_date: date, max_days: int = 365) -> bool:
        """
        Проверка временного периода
        """
        
        if (end_date - start_date).days > max_days:
            raise ValueError(f"Time period cannot exceed {max_days} days")
        
        if start_date > end_date:
            raise ValueError("Start date cannot be after end date")
        return True
    

custom_validators = CustomValidators()
business_validators = BusinessValidators()
data_validators = DataValidators()

def validate_email(func):
    """Декоратор для валидации email"""
    
    def wrapper(email: str):
        return custom_validators.validate_email(email)
    return wrapper

def validate_password_strength(func):
    """Декоратор для валидации сложности пароля"""
    def wrapper(password: str):
        return custom_validators.validate_password(password)
    return wrapper

def pydantic_validate_email(cls, v):
    """Pydantic validator для email"""
    
    if v is None:
        return v
    return custom_validators.validate_email(v)

def pydantic_validate_password(cls, v):
    """Pydantic validator для пароля"""
    
    if v is None:
        return v
    return custom_validators.validate_password(v)

def pydantic_validate_team_name(cls, v):
    """Pydantic validator для названия команды"""
    
    if v is None:
        return v
    return business_validators.validate_team_name(v)

def pydantic_validate_task_title(cls, v):
    """Pydantic validator для заголовка задачи"""
    
    if v is None:
        return v
    return business_validators.validate_task_title(v)

