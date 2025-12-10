from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.auth.backend import get_current_active_user
from app.crud.evaluation import create_evaluation, get_evaluation, get_evaluations_by_task, get_evaluations_by_evaluator, get_user_evaluations, update_evaluation, delete_evaluation, get_task_evaluation_stats, get_user_evaluation_stats, can_user_evaluate_task, has_user_evaluated_task
from app.crud.task import get_task
from app.crud.team import get_team_members
from app.database import get_db
from app.models import User
from app.schemas.evaluation import EvaluationCreate, EvaluationResponse, EvaluationUpdate, EvaluationWithDetailsResponse
from app.services.evaluation_service import EvaluationService
from app.dependencies.auth import get_current_manager

router = APIRouter(prefix="/evaluations", tags=["evaluations"])

@router.post("/", response_model=EvaluationResponse)
def create_new_evaluation(
    evaluation_create: EvaluationCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Создать новую оценку для задачи"""
    
    EvaluationService.validate_evaluation_creation(db, evaluation_create, current_user.id)
    return create_evaluation(db, evaluation_create, current_user.id)

@router.get("/", response_model=list[EvaluationResponse])
def get_my_evaluations(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Получить все мои оценки (где я исполнитель)"""
    return get_user_evaluations(db, current_user.id, skip, limit)

@router.get("/given", response_model=list[EvaluationResponse])
def get_evaluations_given_by_me(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Получить все оценки, которые я выставил"""
    return get_evaluations_by_evaluator(db, current_user.id, skip, limit)

@router.get("/task/{task_id}", response_model=list[EvaluationResponse])
def get_task_evaluations(
    task_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Получить все оценки для задачи"""
    EvaluationService.validate_evaluation_access(db, 0, current_user.id)
    
    return get_evaluations_by_task(db, task_id, skip, limit)

@router.get("/{evaluation_id}", response_model=EvaluationWithDetailsResponse)
def get_evaluation_by_id(
    evaluation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получить оценку по ID с деталями"""
    
    details = EvaluationService.get_evaluation_with_details(db, evaluation_id, current_user.id)
    
    evaluation = details["evaluation"]
    
    return EvaluationWithDetailsResponse(
        id=evaluation.id,
        score=evaluation.score,
        comment=evaluation.comment,
        task_id=evaluation.task_id,
        evaluator_id=evaluation.evaluator_id,
        created_at=evaluation.created_at,
        evaluator_name=details["evaluator_name"],
        task_title=details["task_title"]
    )

@router.put("/{evaluation_id}", response_model=EvaluationResponse)
def update_evaluation_info(
    evaluation_id: int,
    evaluation_update: EvaluationUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Обновить оценку (только автор оценки)"""
    
    EvaluationService.validate_evaluation_modification(db, evaluation_id, current_user.id)
    updated_evaluation = update_evaluation(db, evaluation_id, evaluation_update)
    if not updated_evaluation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation not found"
        )
    return updated_evaluation

@router.delete("/{evaluation_id}")
def delete_evaluation_by_id(
    evaluation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Удалить оценку (только автор оценки или администратор команды)"""
    
    EvaluationService.validate_evaluation_deletion(db, evaluation_id, current_user.id)
    
    success = delete_evaluation(db, evaluation_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation not found"
        )
    return {"message": "Evaluation deleted successfully", "evaluation_id": evaluation_id}

@router.get("/task/{task_id}/statistics")
def get_evaluation_statistics_for_task(
    task_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получить статистику оценок для задачи"""
    
    task = get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    team_members = get_team_members(db, task.team_id)
    if not any(member.id == current_user.id for member in team_members):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this task's team")
    return get_task_evaluation_stats(db, task_id)

@router.get("/user/{user_id}/statistics")
async def get_evaluation_statistics_for_user(
    user_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получить статистику оценок пользователя"""
    
    from app.dependencies.auth import get_current_manager
    
    if user_id != current_user.id:
        await get_current_manager(current_user)
    return get_user_evaluation_stats(db, user_id)

@router.get("/user/{user_id}/performance")
async def get_user_performance_metrics(
    user_id: int,
    days: Optional[int] = Query(None, ge=1, le=365),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получить метрики производительности пользователя"""
    
    if user_id != current_user.id:
        await get_current_manager(current_user)
    return EvaluationService.get_user_perfomance_metrics(db, user_id, days)
