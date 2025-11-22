from fastapi import status
from datetime import datetime, timedelta


class TestTasks:
    """Тесты для функционала задач"""
    
    def test_create_task(self, client, auth_headers, create_user_func):
        """Тест создания задачи"""
        
        team_data = {"name": "Test Team"}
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
            "description": "Test task description",
            "assignee_id": 2,
            "team_id": team_id,
            "deadline": (datetime.now() + timedelta(days=7)).isoformat()
        }
        response = client.post("/tasks/", json=task_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["title"] == task_data["title"]
        assert data["description"] == task_data["description"]
        assert data["assignee_id"] == task_data["assignee_id"]
        assert data["team_id"] == task_data["team_id"]
        assert data["status"] == "OPEN"
        
    def test_get_my_tasks(self, client, auth_headers, create_user_func):
        """Тест получения моих задач"""
        
        team_data = {"name": "Team"}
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
                "assignee_id": 1,
                "team_id": team_id
        }
        client.post("/tasks/", json=task_data, headers=auth_headers)
        
        response = client.get("/tasks/", headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) > 0
        assert data[0]["title"] == task_data["title"]
        
    def test_get_assigned_tasks(self, client, auth_headers, create_user_func):
        """Тест получения назначенных задач"""
        
        team_data = {"name": "Test Team"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        team_id = team_response.json()["id"]
        
        task_data = {
            "title": "Assigned Task",
                "assignee_id": 1,
                "team_id": team_id
        }
        client.post("/tasks/", json=task_data, headers=auth_headers)
        response = client.get("/tasks/assigned", headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) > 0
        assert data[0]["title"] == task_data["title"]
        assert data[0]["assignee_id"] == 1

    def test_update_task_status(self, client, auth_headers, create_user_func):
        """Тест обновления статуса задачи"""
        
        team_data = {"name": "Test Team"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        team_id = team_response.json()["id"]
        
        task_data = {
            "title": "Test Task",
            "assignee_id": 1,
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        status_update = {"status": "IN_PROGRESS"}
        response = client.patch(f"/tasks/{task_id}/status", json=status_update, headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["status"] == "IN_PROGRESS"
        
    def test_delete_task(self, client, auth_headers, create_user_func):
        """Тест удаления задачи"""
        
        team_data = {"name": "Test Team"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        team_id = team_response.json()["id"]
        
        task_data = {
            "title": "Test Task",
                "assignee_id": 1,
                "team_id": team_id
        }
        
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        
        response = client.delete(f"/tasks/{task_id}", headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert "message" in data
        assert data["task_id"] == task_id
        
        get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)
        assert get_response.status_code == status.HTTP_404_NOT_FOUND
        
    def test_task_validation(self, client, auth_headers):
        """Тест валидации данных задачи"""
        
        invalid_task_data = {
            "title": "A",
            "assignee_id": 1,
            "team_id": 1
        }
        
        response = client.post("/tasks/", json=invalid_task_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        
        invalid_task_data = {
            "title": "Valid Title",
            "assignee_id": 1,
            "team_id": 1,
            "deadline": "2020-01-01T00:00:00"
        }
        
        response = client.post("/tasks/", json=invalid_task_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_task_access_control(self, client, auth_headers, create_user_func):
        """Тест контроля доступа к задачам"""
        
        team_data = {"name": "Test Team"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        team_id = team_response.json()["id"]
        
        task_data = {
            "title": "Private Task",
            "assignee_id": 1,
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        
        user2_data = {
            "email": "user2@example.com",
            "password": "User2pass123",
            "full_name": "Second User"
        }
        create_user_func(client, user2_data)
        
        login_data = {
            "username": user2_data["email"],
            "password": user2_data["password"]
        }
        login_response = client.post("/auth/login", data=login_data)
        user2_headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
        response = client.get(f"/tasks/{task_id}", headers=user2_headers)
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    
    class TestTaskStatistics:
        """Тесты для статистики задач"""
        
        def test_team_task_statistics(self, client, auth_headers):
            """Тест получения статистики по задачам команды"""
            
            team_data = {"name": "Test Team"}
            team_response = client.post("/teams/", json=team_data, headers=auth_headers)
            team_id = team_response.json()["id"]
            
            task_data = [
                {"title": "Task 1", "assignee_id": 1, "team_id": team_id, "status": "OPEN"},
                {"title": "Task 2", "assignee_id": 1, "team_id": team_id, "status": "IN_PROGRESS"},
                {"title": "Task 3", "assignee_id": 1, "team_id": team_id, "status": "COMPLETED"},
            ]
            
            for task in task_data:
                client.post("/tasks/", json=task, headers=auth_headers)
            
            response = client.get(f"/tasks/team/{team_id}/statistics", headers=auth_headers)
            
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            
            assert data["total"] == 3
            assert data["open"] == 1
            assert data["in_progress"] == 1
            assert data["completed"] == 1
            assert 0 <= data["completion_rate"] <= 100