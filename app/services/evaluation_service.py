from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from typing import Optional

from app.crud.evaluation import can_user_evaluate_task, has_user_evaluated_task, get_evaluation, get_task_evaluation_stats
from app.crud.task import get_task
from app.crud.team import is_team_manager_or_admin, get_team_members
from app.models import Evaluation
from app.schemas.evaluation import EvaluationCreate, EvaluationUpdate

class EvaluationService:
    """Сервис для бизнес-логики оценок"""
    
    @staticmethod
    def validate_evaluation_creation(db: Session, evaluation_data: EvaluationCreate, evaluator_id: int) -> bool:
        """
        Валидация создания оценки
        """
        
        task = get_task(db, evaluation_data.task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        from app.models.task import TaskStatus
        if task.status != TaskStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot evaluate task that is not completed"
            )
        if not can_user_evaluate_task(db, evaluation_data.task_id, evaluator_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, 
                detail="You don't have permission to evaluate this task"
            )
        if has_user_evaluated_task(db, evaluation_data.task_id, evaluator_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You have already evaluated this task"
            )
        return True
    
    @staticmethod
    def validate_evaluation_access(db: Session, evaluation_id: int, user_id: int) -> Evaluation:
        """
        Валидация доступа к оценке
        """
        
        evaluation = get_evaluation(db, evaluation_id)
        if not evaluation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluation not found"
            )
        task = get_task(db, evaluation.task_id)
        team_members = get_team_members(db, task.team_id) # type: ignore
        
        if not any(member.id == user_id for member in team_members):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You don't have access to this evaluation")
        return evaluation
    
    @staticmethod
    def validate_evaluation_modification(db: Session, evaluation_id: int, user_id: int) -> Evaluation:
        """
        Валидация прав на изменение оценки
        """
        
        evaluation = EvaluationService.validate_evaluation_access(db, evaluation_id, user_id)
        
        if evaluation.evaluator_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="You can only modify your own evaluations"
            )
        return evaluation
    
    @staticmethod
    def validate_evaluation_deletion(db: Session, evaluation_id: int, user_id: int) -> Evaluation:
        """
        Валидация прав на удаление оценки
        """
        evaluation = EvaluationService.validate_evaluation_access(db, evaluation_id, user_id)
        
        from app.crud.team import is_team_admin
        task = get_task(db, evaluation.task_id)
        
        can_delete = (
            evaluation.evaluator_id == user_id or
            is_team_admin(db, task.team_id, user_id) # type: ignore
        )
        
        if not can_delete:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="You don't have permission to delete this evaluation"
            )
        return evaluation
    
    @staticmethod
    def get_evaluation_with_details(db: Session, evaluation_id: int, user_id: int) -> dict:
        """
        Получить оценку с деталями
        """
        evaluation = EvaluationService.validate_evaluation_access(db, evaluation_id, user_id)
        
        from app.crud.user import get_user_by_id
        evaluator = get_user_by_id(db, evaluation.evaluator_id)
        task = get_task(db, evaluation.task_id)
        
        return {
            "evaluation": evaluation,
            "evaluator_name": evaluator.full_name if evaluator else None,
            "task_title": task.title if task else None
        }
    
    @staticmethod
    def get_user_perfomance_metrics(db: Session, user_id: int, days: Optional[int] = None) -> dict:
        """
        Получить метрики производительности пользователя
        """
        from datetime import datetime, timedelta
        from app.crud.evaluation import get_user_evaluations
        
        evaluations = get_user_evaluations(db, user_id)
        
        if days:
            cutoff_date = datetime.now() - timedelta(days=days)
            evaluations = [e for e in evaluations if e.created_at >= cutoff_date]
        if not evaluations:
            return {
                "total_evaluations": 0,
                "average_score": 0,
                "recent_trend": 0,
                "score_distribution": {1: 0, 2: 0, 3: 0, 4: 0, 5: 0},
                "performance_rating": "No data"
            }
        
        scores = [eval_obj.score for eval_obj in evaluations]
        average_score = sum(scores) / len(scores)
        
        recent_evaluations = evaluations[-10:]
        previous_evaluations = evaluations[-20:-10] if len(evaluations) >= 20 else evaluations[:10]
        recent_avg = sum(e.score for e in recent_evaluations) / len(recent_evaluations) if recent_evaluations else 0
        previous_avg = sum(e.score for e in previous_evaluations) / len(previous_evaluations) if previous_evaluations else 0
        
        trend = recent_avg - previous_avg if previous_avg > 0 else 0
        
        if average_score >= 4.5:
            performance_rating = "Excellent"
        elif average_score >= 4.0:
            performance_rating = "Very Good"
        elif average_score >= 3.5:
            performance_rating = "Good"
        elif average_score >= 3.0:
            performance_rating = "Satisfactory"
        else:
            performance_rating = "Needs Improvement"
        
        return {
            "total_evaluations": len(evaluations),
            "average_score": round(average_score, 2),
            "recent_trend": round(trend, 2),
            "score_distribution": {i: scores.count(i) for i in range(1, 6)},
            "performance_rating": performance_rating
        }
        