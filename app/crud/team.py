from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from sqlalchemy import and_

from app.models import Team, UserTeam, User, TeamRole
from app.schemas.team import TeamCreate, TeamUpdate

def create_team(db: Session, team_create: TeamCreate, creator_id: int) -> Team:
    """Создать новую команду"""
    try:
        db_team = Team(
            name=team_create.name,
            description=team_create.description,
            created_by=creator_id
        )
        db.add(db_team)
        db.commit()
        db.refresh(db_team)
        
        user_team = UserTeam(
            user_id=creator_id,
            team_id=db_team.id,
            role=TeamRole.ADMIN
        )
        db.add(user_team)
        db.commit()
        
        return db_team
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def get_team(db: Session, team_id: int) -> Optional[Team]:
    """Получить команду по ID"""
    
    return db.query(Team).filter(Team.id == team_id).first()

def get_user_teams(db: Session, user_id: int) -> list[Team]:
    """Получить все команды пользователя"""
    
    return db.query(Team).join(UserTeam).filter(UserTeam.user_id == user_id).all()

def get_team_members(db: Session, team_id: int) -> list[User]:
    """Получить всех участников команды"""
    
    return db.query(User).join(UserTeam).filter(UserTeam.team_id == team_id).all()

def update_team(db: Session, team_id: int, team_update: TeamUpdate) -> Optional[Team]:
    """Обновить данные команды"""
    try:
        team = get_team(db, team_id)
        if not team:
            return None
        
        update_data = team_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(team, field, value)
        
        db.commit()
        db.refresh(team)
        return team
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def delete_team(db: Session, team_id: int) -> bool:
    """Удалить команду"""
    try:
        team = get_team(db, team_id)
        if not team:
            return False
        
        db.query(UserTeam).filter(UserTeam.team_id == team_id).delete()
        
        db.delete(team)
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def add_user_to_team(db: Session, team_id: int, user_id: int, role: TeamRole = TeamRole.MEMBER) -> bool:
    """Добавить пользователя в команду"""
    try:
        existing = db.query(UserTeam).filter(
            and_(UserTeam.team_id == team_id, UserTeam.user_id == user_id)
        ).first()
        
        if existing:
            return False
        
        user_team = UserTeam(
            user_id=user_id,
            team_id=team_id,
            role=role
        )
        db.add(user_team)
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def remove_user_from_team(db: Session, team_id: int, user_id: int) -> bool:
    """Удалить пользователя из команды"""
    try:
        user_team = db.query(UserTeam).filter(and_(UserTeam.team_id == team_id, UserTeam.user_id == user_id)).first()
        
        if not user_team:
            return False
        
        db.delete(user_team)
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def update_user_role_in_team(db: Session, team_id: int, user_id: int, role: TeamRole) -> bool:
    """Изменить роль пользователя в команде"""
    try:
        user_team = db.query(UserTeam).filter(and_(UserTeam.team_id == team_id, UserTeam.user_id == user_id)).first()
        
        if not user_team:
            return False
        
        user_team.role = role
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def get_user_team_role(db: Session, team_id: int, user_id: int) -> Optional[TeamRole]:
    """Получить роль пользователя в команде"""
    
    user_team = db.query(UserTeam).filter(and_(UserTeam.team_id == team_id, UserTeam.user_id == user_id)).first()
    
    return user_team.role if user_team else None

def is_team_admin(db: Session, team_id: int, user_id: int) -> bool:
    """Проверить, является ли пользователь администратором команды"""
    
    role = get_user_team_role(db, team_id, user_id)
    return role == TeamRole.ADMIN

def is_team_manager_or_admin(db: Session, team_id: int, user_id: int) -> bool:
    """Проверить, является ли пользователь менеджером или администратором команды"""
    
    role = get_user_team_role(db, team_id, user_id)
    return role in [TeamRole.MANAGER, TeamRole.ADMIN]
