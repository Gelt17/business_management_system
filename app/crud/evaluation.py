from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from sqlalchemy import and_

from app.models import Evaluation, Task
from app.schemas.evaluation import EvaluationCreate, EvaluationUpdate

def create_evaluation(db: Session, evaluation_create: EvaluationCreate, evaluator_id: int) -> Evaluation:
    """Создать новую оценку"""
    try:
        db_evaluation = Evaluation(
            score=evaluation_create.score,
            comment=evaluation_create.comment,
            task_id=evaluation_create.task_id,
            evaluator_id=evaluator_id
        )
        
        db.add(db_evaluation)
        db.commit()
        db.refresh(db_evaluation)
        return db_evaluation
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def get_evaluation(db: Session, evaluation_id: int) -> Optional[Evaluation]:
    """Получить оценку по ID"""
    
    return db.query(Evaluation).filter(Evaluation.id == evaluation_id).first()

def get_evaluations_by_task(db: Session, task_id: int, skip: int = 0, limit: int = 100) -> list[Evaluation]:
    """Получить все оценки для задачи"""
    
    return db.query(Evaluation).filter(Evaluation.task_id == task_id).offset(skip).limit(limit).all()

def get_evaluations_by_evaluator(db: Session, evaluator_id: int, skip: int = 0, limit: int = 100) -> list[Evaluation]:
    """Получить все оценки, выставленные пользователем"""
    return db.query(Evaluation).filter(Evaluation.evaluator_id == evaluator_id).offset(skip).limit(limit).all()

def get_user_evaluations(db: Session, user_id: int, skip: int = 0, limit: int = 100) -> list[Evaluation]:
    """Получить все оценки пользователя (где он исполнитель задач)"""
    
    return db.query(Evaluation).join(Task).filter(Task.assignee_id == user_id).offset(skip).limit(limit).all()

def update_evaluation(db: Session, evaluation_id: int, evaluation_update: EvaluationUpdate) -> Optional[Evaluation]:
    """Обновить оценку"""
    
    try:
        evaluation = get_evaluation(db, evaluation_id)
        if not evaluation:
            return None
        
        update_data = evaluation_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(evaluation, field, value)
        
        db.commit()
        db.refresh(evaluation)
        return evaluation
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def delete_evaluation(db: Session, evaluation_id: int) -> bool:
    """Удалить оценку"""
    try:
        evaluation = get_evaluation(db, evaluation_id)
        if not evaluation:
            return False
        
        db.delete(evaluation)
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed: {str(e)}"
        )

def get_task_evaluation_stats(db: Session, task_id: int) -> dict:
    """Получить статистику оценок для задачи"""
    
    evaluations = get_evaluations_by_task(db, task_id)
    
    if not evaluations:
        return {
            "count": 0,
            "average_score": 0,
            "min_score": 0,
            "max_score": 0
        }
    
    scores = [eval_obj.score for eval_obj in evaluations]
    
    return {
        "count": len(evaluations),
        "average_score": sum(scores) / len(scores),
        "min_score": min(scores),
        "max_score": max(scores)
    }

def get_user_evaluation_stats(db: Session, user_id: int) -> dict:
    """Получить статистику оценок пользователя"""
    
    evaluations = get_user_evaluations(db, user_id)
    
    if not evaluations:
        return {
            "total_evaluations": 0,
            "average_score": 0,
            "score_distribution": {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        }
    
    scores = [eval_obj.score for eval_obj in evaluations]
    score_distribution = {i: scores.count(i) for i in range(1, 6)}
    
    return {
        "total_evaluations": len(evaluations),
        "average_score": sum(scores) / len(scores),
        "score_distribution": score_distribution
    }
    
def can_user_evaluate_task(db: Session, task_id: int, user_id: int) -> bool:
    """Проверить, может ли пользователь оценить задачу"""
    from app.crud.task import get_task
    from app.crud.team import is_team_manager_or_admin
    
    task = get_task(db, task_id)
    if not task:
        return False
    
    from app.models.task import TaskStatus
    if task.status != TaskStatus.COMPLETED:
        return False
    
    return is_team_manager_or_admin(db, task.team_id, user_id)

def has_user_evaluated_task(db: Session, task_id: int, evaluator_id: int) -> bool:
    """Проверить, оценил ли пользователь уже эту задачу"""
    existing_evaluation = db.query(Evaluation).filter(and_(Evaluation.task_id == task_id, Evaluation.evaluator_id == evaluator_id)).first()
    return existing_evaluation is not None

