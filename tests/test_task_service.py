import pytest
from fastapi import status
from unittest.mock import Mock, patch

from app.services.task_service import TaskService
from app.schemas.task import TaskCreate, TaskStatus

class TestTaskService:
    """Тесты для сервиса задач"""
    
    def test_validate_task_creation_success(self, db_session):
        """Тест успешной валидации создания задачи"""
        
        with patch('app.services.task_service.get_team_members') as mock_members, patch('app.services.task_service.is_team_manager_or_admin') as mock_permission:
            mock_members.return_value = [
                Mock(id=1, full_name="User 1"),
                Mock(id=2, full_name="User 2")
            ]
            mock_permission.return_value = True
            
            task_data = TaskCreate(
                title="Test Task",
                description="Test description",
                assignee_id=2,
                team_id=1
            )
            
            result = TaskService.validate_task_creation(db_session, task_data, 1)
            
            assert result is True
    
    def test_validate_task_creation_not_team_member(self, db_session):
        """Тест валидации, когда создатель не в команде"""
        
        with patch('app.services.task_service.get_team_members') as mock_members:
            mock_members.return_value = [Mock(id=2, full_name="User 2")]
            
            task_data = TaskCreate(
                title="Test Task",
                assignee_id=2,
                team_id=1
            )
            with pytest.raises(Exception) as exc_info:
                TaskService.validate_task_creation(db_session, task_data, 1)
                
            assert "not a member" in str(exc_info.value.detail)  # type: ignore
                
    def test_validate_task_creation_assignee_not_member(self, db_session):
        """Тест валидации, когда назначенный не в команде"""
        
        with patch('app.services.task_service.get_team_members') as mock_members, patch('app.services.task_service.is_team_manager_or_admin') as mock_permission:
            mock_members.return_value = [Mock(id=1, full_name="User 1")]
            mock_permission.return_value = True
            
            task_data = TaskCreate(
                title="Test Task",
                assignee_id=2,
                team_id=1
            )
            
            with pytest.raises(Exception) as exc_info:
                TaskService.validate_task_creation(db_session, task_data, 1)
            
            assert "Assignee must be a member" in str(exc_info.value.detail) # type: ignore
    
    def test_validate_task_access_success(self, db_session):
        """Тест успешной валидации доступа к задаче"""
        
        with patch('app.services.task_service.get_task') as mock_get_task, patch('app.services.task_service.get_team_members') as mock_members:
            mock_task = Mock()
            mock_task.team_id = 1
            mock_get_task.return_value = mock_task
            
            mock_members.return_value = [Mock(id=1, full_name="User 1")]
            
            result = TaskService.validate_task_access(db_session, 1, 1)
            
            assert result == mock_task
    
    def test_get_user_task_statistics(self, db_session):
        """Тест получения статистики задач пользователя"""
        
        with patch('app.services.task_service.get_user_tasks') as mock_tasks:
            mock_task1 = Mock()
            mock_task1.status = TaskStatus.OPEN
            mock_task1.deadline = None
            
            mock_task2 = Mock()
            mock_task2.status = TaskStatus.IN_PROGRESS
            mock_task2.deadline = None
            
            mock_task3 = Mock()
            mock_task3.status = TaskStatus.COMPLETED
            mock_task3.deadline = None
            
            mock_tasks.return_value = [mock_task1, mock_task2, mock_task3]
            
            statistics = TaskService.get_user_task_statistics(db_session, 1)
            
            assert statistics["total"] == 3
            assert statistics["open"] == 1
            assert statistics["in_progress"] == 1
            assert statistics["completed"] == 1
            assert statistics["completion_rate"] == pytest.approx(33.33, 0.01)
            
    def test_can_view_task(self, db_session):
        """Тест проверки возможности просмотра задачи"""
                
        with patch('app.services.task_service.TaskService.validate_task_access') as mock_validate:
                    
            mock_validate.return_value = Mock()
            result = TaskService.can_user_view_task(db_session, 1, 1)
            assert result is True
            
            mock_validate.side_effect = Exception("No access")
            result = TaskService.can_user_view_task(db_session, 1, 1)
            assert result is False
    

class TestTaskDependecies:
    """Тесты для зависимостей задач"""
    
    def test_get_task_with_access_success(self, client, auth_headers):
        """Тест зависимости получения задачи с доступом"""
        
        team_data = {"name": "Test Team"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        # print(f"Status Code: {team_response.status_code}")
        # print(f"Response JSON: {team_response.json()}")
        team_id = team_response.json()["id"]
        
        task_data = {
            "title": "Test Task",
            "assignee_id": 1,
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        # print(f"Status Code: {task_response.status_code}")
        # print(f"Response JSON: {task_response.json()}")
        task_id = task_response.json()["id"]
        response = client.get(f"/tasks/{task_id}", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
    
    def test_task_modification_permissions(self, client, auth_headers, create_user_func):
        """Тест прав на изменение задачи"""
        
        team_data = {"name": "Team Test"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        team_id = team_response.json()["id"]
        
        user_data = {
            "email": "member@example.com",
            "password": "Memberpass123",
            "full_name": "Team Member"
        }
        create_user_func(client, user_data)
        add_member_data = {"user_id": 2, "role": "member"}
        client.post(f"/teams/{team_id}/members", json=add_member_data, headers=auth_headers)
        
        task_data = {
            "title": "Test Task",
            "assignee_id": 2, 
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        
        login_data = {
            "username": user_data["email"],
            "password": user_data["password"]
        }
        login_response = client.post("/auth/login", data=login_data)
        user2_headers = {"Authorization": f"Bearer {login_response.json()["access_token"]}"}
        update_data = {"status": "IN_PROGRESS"}
        response = client.patch(f"/tasks/{task_id}/status", json=update_data, headers=user2_headers)
        # print(f"Status update response: {response.status_code}")
        # print(f"Status update response JSON: {response.json()}")
        assert response.status_code == status.HTTP_200_OK
    
        response = client.delete(f"/tasks/{task_id}", headers=user2_headers)
        assert response.status_code == status.HTTP_403_FORBIDDEN
        