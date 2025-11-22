from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.backend import get_current_active_user
from app.crud.user import update_user, delete_user, get_user_by_id
from app.database import get_db
from app.schemas.user import UserResponse, UserUpdate

router = APIRouter(prefix="/users",  tags=["users"])

@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user=Depends(get_current_active_user)
):
    """Получить профиль текущего пользователя"""
    
    return current_user

@router.put("/me", response_model=UserResponse)
async def update_current_user_profile(
    user_update: UserUpdate,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Обновить профиль текущего пользователя"""
    
    updated_user = update_user(db, current_user.id, user_update)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return updated_user

@router.delete("/me")
async def delete_current_user_account(
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Удалить аккаунт текущего пользователя (без восстановления)"""
    
    success = delete_user(db, current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {
        "message": "User account deleted successfully",
        "user_id": current_user.id
    }

@router.get("/{user_id}", response_model=UserResponse)
async def get_by_id_endpoint(
    user_id: int,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получить пользователя по ID (только для менеджеров и администраторов)"""
    
    from app.dependencies import get_current_manager
    
    await get_current_manager(current_user)
    
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user

@router.put("/{user_id}", response_model=UserResponse)
async def update_user_by_id(
    user_id: int,
    user_update: UserUpdate,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Обновить пользователя по ID (только для администраторов)"""
    
    from app.dependencies.auth import check_admin_role
    check_admin_role(current_user)
    
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    updated_user = update_user(db, user_id, user_update)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return updated_user