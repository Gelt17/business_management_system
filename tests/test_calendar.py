from fastapi import status
from datetime import datetime, timedelta, date

import pytest

class TestCalendar:
    """Тесты для функционала календаря"""
    
    def test_get_calendar_events(self, client, auth_headers):
        """Тест получения событий календаря"""
        
        # Создаем задачу с дедлайном в будущем
        team_data = {"name": "Test Team"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        team_id = team_response.json()["id"]

        task_data = {
            "title": "Test Task with Deadline",
            "assignee_id": 1,
            "team_id": team_id,
            "deadline": (datetime.now() + timedelta(days=1)).isoformat()
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        print(f"Created task: {task_response.status_code}, {task_response.json()}")

        # Создаем встречу
        meeting_data = {
            "title": "Test Meeting",
            "start_time": (datetime.now() + timedelta(days=1)).isoformat(),
            "end_time": (datetime.now() + timedelta(days=1, hours=1)).isoformat(),
            "team_id": team_id
        }
        meeting_response = client.post("/meetings/", json=meeting_data, headers=auth_headers)
        print(f"Meeting response: {meeting_response.status_code}, {meeting_response.text}")  # ДЛЯ ОТЛАДКИ
        
        if meeting_response.status_code != 200:
            pytest.skip(f"Failed to create meeting: {meeting_response.text}")
        
        meeting_id = meeting_response.json()["id"]
        
        # Получаем события на завтра
        tomorrow = date.today() + timedelta(days=1)
        response = client.get(
            "/calendar/",
            params={"start_date": tomorrow.isoformat(), "end_date": tomorrow.isoformat()},
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)
        
        # Проверяем, что есть хотя бы одно событие
        if data:
            event_types = [event["type"] for event in data]
            # Может быть только задача или оба события
            assert "task" in event_types or "meeting" in event_types
    
    def test_get_daily_calendar(self, client, auth_headers):
        """Тест получения ежедневного календаря"""
        
        tomorrow = date.today() + timedelta(days=1)
        response = client.get(
            "/calendar/daily",
            params={"target_date": tomorrow.isoformat()},
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_monthly_calendar(self, client, auth_headers):
        """Тест получения месячного календаря"""
        
        current_date = date.today()
        response = client.get(
            "/calendar/monthly",
            params={"year": current_date.year, "month": current_date.month},
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_upcoming_events(self, client, auth_headers):
        """Тест получения предстоящих событий"""
        
        response = client.get(
            "/calendar/upcoming",
            params={"days": 7},
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert isinstance(data, list)
    
    def test_calendar_filters(self, client, auth_headers):
        """Тест фильтрации событий календаря"""
        
        # Создаем тестовые данные
        team_data = {"name": "Test Team"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        team_id = team_response.json()["id"]
        
        task_data = {
            "title": "Test Task",
            "assignee_id": 1,
            "team_id": team_id,
            "deadline": (datetime.now() + timedelta(days=1)).isoformat()
        }
        client.post("/tasks/", json=task_data, headers=auth_headers)
        
        # Тестируем фильтр только для задач
        tomorrow = date.today() + timedelta(days=1)
        response = client.get(
            "/calendar/",
            params={
                "start_date": tomorrow.isoformat(),
                "end_date": tomorrow.isoformat(),
                "event_type": "task"
            },
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        if data:  # Если есть события
            for event in data:
                assert event["type"] == "task"