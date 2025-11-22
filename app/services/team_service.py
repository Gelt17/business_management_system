from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.crud.team import get_team, is_team_admin, is_team_manager_or_admin
from app.utils.validators import business_validators

class TeamService:
    """Сервис для бизнес-логики команд"""
    
    @staticmethod
    def validate_team_access(db: Session, team_id: int, user_id: int, require_admin: bool = False):
        """
        Валидация доступа к команде
        """
        
        team = get_team(db, team_id)
        if not team:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
        if require_admin:
            if not is_team_admin(db, team_id, user_id):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required for this operation")
        else:
            if not is_team_manager_or_admin(db, team_id, user_id):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Manager or admin access required for this operation")
        return team
    
    @staticmethod
    def validate_team_creation_data(name: str, description: Optional[str] = None):
        """
        Валидация данных для создания команды
        """
        
        try:
            business_validators.validate_team_name(name)
            
            if description and len(description) > 500:
                raise ValueError("Description must be less than 500 characters")
            return True
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    
    @staticmethod
    def validate_member_addition(db: Session, team_id: int, current_user_id: int, target_user_id: int):
        """
        Валидация добавления участника в команду
        """
        
        TeamService.validate_team_access(db, team_id, current_user_id, require_admin=False)
        
        if current_user_id == target_user_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot add yourself to the team")
        return True
    