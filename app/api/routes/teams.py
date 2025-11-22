from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.backend import get_current_active_user
from app.crud.team import create_team, get_team, get_user_teams, get_team_members, update_team, delete_team, add_user_to_team, remove_user_from_team, update_user_role_in_team, is_team_admin, is_team_manager_or_admin
from app.database import get_db
from app.models import User
from app.schemas.team import TeamCreate, TeamResponse, TeamUpdate, TeamWithMembersResponse, AddUserToRequest, UpdateUserRoleRequest
from app.services.team_service import TeamService

router = APIRouter(prefix="/teams", tags=["teams"])

@router.post("/", response_model=TeamResponse)
def create_new_team(
    team_create: TeamCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Создать новую команду"""
    
    TeamService.validate_team_creation_data(team_create.name, team_create.description)
    
    return create_team(db, team_create, current_user.id)

@router.get("/", response_model=list[TeamResponse])
def get_my_teams(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Получить все мои команды"""
    
    return get_user_teams(db, current_user.id)

@router.get("/{team_id}", response_model=TeamWithMembersResponse)
def get_team_by_id(team_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Получить команду по ID с участниками"""
    
    team = get_team(db, team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    
    if not any(member.id == current_user.id for member in get_team_members(db, team_id)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a member of this team")
    
    members = get_team_members(db, team_id)
    
    return TeamWithMembersResponse(id=team.id, name=team.name, description=team.description, created_by=team.created_by, created_at=team.created_at, members=members) #type: ignore

@router.put("/{team_id}", response_model=TeamResponse)
def update_team_info(team_id: int, team_update: TeamUpdate, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Обновить информацию о команде (только для администраторов)"""
    
    TeamService.validate_team_access(db, team_id, current_user.id, require_admin=True)
    
    if team_update.name:
        TeamService.validate_team_creation_data(team_update.name, team_update.description)
    
    updated_team = update_team(db, team_id, team_update)
    if not updated_team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    
    return updated_team

@router.delete("/{team_id}")
def delete_team_by_id(team_id: int, current_user = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Удалить команду (только для администраторов)"""
    
    team = get_team(db, team_id)
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Team not found"
        )
    
    if not is_team_admin(db, team_id, current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team admin can delete team")
    
    success = delete_team(db, team_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    
    return {"message": "Team deleted successfully", "team_id": team_id}

@router.post("/{team_id}/members", status_code=status.HTTP_201_CREATED)
def add_member_to_team(team_id: int, add_request: AddUserToRequest, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Добавить участника в команду (только для менеджеров и администраторов)"""
    
    TeamService.validate_member_addition(db, team_id, current_user.id, add_request.user_id)
        
    success = add_user_to_team(db, team_id, add_request.user_id, add_request.role)
    if not success:
        HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User is already in the team or user not found")
    
    return {"message": "User added to team successfully"}

@router.delete("/{team_id}/members/{user_id}")
def remove_member_from_team(team_id: int, user_id: int, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Удалить участника из команды (только для менеджеров и администраторов)"""
    
    team = get_team(db, team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    
    if not is_team_manager_or_admin(db, team_id, current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team managers and admins can remove members")
    
    if user_id == current_user.id and is_team_admin(db, team_id, current_user.id):
        from app.crud.team import get_team_members
        
        members = get_team_members(db, team_id)
        admin_count = sum(1 for member in members if is_team_admin(db, team_id, member.id))
        
        if admin_count <= 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot remove the last admin from the team")
    
    success = remove_user_from_team(db, team_id, user_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found in team")
    
    return {"message": "User removed from team successfully"}

@router.put("/{team_id}/members/{user_id}/role")
def update_member_role(team_id: int, user_id: int, role_request: UpdateUserRoleRequest, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Изменить роль участника в команде (только для администраторов)"""
    
    team = get_team(db, team_id)
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found"
        )
    
    if not is_team_admin(db, team_id, current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only team admin can change member roles"
        )
    
    success = update_user_role_in_team(db, team_id, user_id, role_request.role)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found in team")
    return {"message": "User role updated successfully"}
