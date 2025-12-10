from fastapi import Depends, HTTPException, status

from app.auth.backend import get_current_active_user
from app.models.user import UserRole

# def check_manager_role(current_user):
#     """Синхронная проверка роли менеджера"""
#     if current_user.role not in [UserRole.MANAGER, UserRole.ADMIN]:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail="Manager or admin access required"
#             )

# def check_admin_role(current_user):
#     """Синхронная проверка роли администратора"""
#     if current_user.role != UserRole.ADMIN:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail="Admin access required"
#         )

async def get_current_manager(current_user = Depends(get_current_active_user)):
    """Зависимость для проверки роли менеджера"""
    
    if current_user.role not in [UserRole.MANAGER, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Manager or admin access required"
            )
    return current_user

async def get_current_admin(current_user = Depends(get_current_active_user)):
    """Зависимость для проверки роли администратора"""
    
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
            )
    return current_user