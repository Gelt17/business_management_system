import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta

class TestFullSystem:
    """Тестирование полного цикла работы системы"""
    
    def test_full_user_flow(self, client, auth_headers):
        """Полный цикл: пользователь → команда → задача → встреча → оценка"""
        
        # 1. Создание команды
        team_data = {"name": "Test Flow Team", "description": "Тестовая команда"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        assert team_response.status_code == 200
        team_id = team_response.json()["id"]
        
        # 2. Создание задачи
        task_data = {
            "title": "Test Flow Task",
            "description": "Тестовая задача для полного цикла",
            "assignee_id": 1,
            "team_id": team_id,
            "deadline": (datetime.now() + timedelta(days=7)).isoformat()
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        assert task_response.status_code == 200
        task_id = task_response.json()["id"]
        
        # 3. Создание встречи
        meeting_data = {
            "title": "Test Flow Meeting",
            "start_time": (datetime.now() + timedelta(days=1)).isoformat(),
            "end_time": (datetime.now() + timedelta(days=1, hours=1)).isoformat(),
            "team_id": team_id
        }
        meeting_response = client.post("/meetings/", json=meeting_data, headers=auth_headers)
        assert meeting_response.status_code == 200
        meeting_id = meeting_response.json()["id"]
        
        # 4. Получение календаря
        calendar_response = client.get("/calendar/upcoming?days=7", headers=auth_headers)
        assert calendar_response.status_code == 200
        calendar_events = calendar_response.json()
        assert len(calendar_events) >= 2  # Должны быть и задача и встреча
        
        # 5. Завершение задачи
        status_update = {"status": "COMPLETED"}
        complete_response = client.patch(f"/tasks/{task_id}/status", json=status_update, headers=auth_headers)
        assert complete_response.status_code == 200
        
        # 6. Создание оценки
        evaluation_data = {
            "score": 5,
            "comment": "Отличная работа!",
            "task_id": task_id
        }
        evaluation_response = client.post("/evaluations/", json=evaluation_data, headers=auth_headers)
        assert evaluation_response.status_code == 200
        
        print("✅ Полный цикл тестирования пройден успешно!")
    
    def test_frontend_pages(self, client, auth_headers):
        """Тестирование доступности всех страниц фронтенда"""
        
        pages = ["/dashboard", "/tasks", "/teams", "/meetings", "/calendar"]
        
        for page in pages:
            response = client.get(page, headers=auth_headers)
            assert response.status_code == 200
            print(f"✅ Страница {page} доступна")
    
    def test_admin_panel(self, client):
        """Тестирование доступности админ-панели"""
        
        # Админ-панель должна быть доступна
        response = client.get("/admin")
        assert response.status_code == 200
        print("✅ Админ-панель доступна")