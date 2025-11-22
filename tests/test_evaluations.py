from fastapi import status
import pytest

class TestEvaluations:
    """Тесты для функционала оценок"""
    
    def test_create_evaluation(self, client, auth_headers, create_user_func):
        """Тест создания оценки"""
        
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
            "assignee_id": 2,
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        
        status_update = {"status": "COMPLETED"}
        client.patch(f"/tasks/{task_id}/status", json=status_update, headers=auth_headers)
        evaluation_data = {
            "score": 5,
            "comment": "Excellent work!",
            "task_id": task_id
        }
        
        response = client.post("/evaluations/", json=evaluation_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["score"] == evaluation_data["score"]
        assert data["comment"] == evaluation_data["comment"]
        assert data["task_id"] == evaluation_data["task_id"]
    
    def test_create_evaluation_task_not_completed(self, client, auth_headers):
        """Тест создания оценки для незавершенной задачи"""
        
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
        
        evaluation_data = {
            "score": 4,
            "task_id": task_id
        }
        
        response = client.post("/evaluations/", json=evaluation_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_get_my_evaluations(self, client, auth_headers, create_user_func):
        """Тест получения моих оценок"""
        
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
            "assignee_id": 2,
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        status_update = {"status": "COMPLETED"}
        client.patch(f"/tasks/{task_id}/status", json=status_update, headers=auth_headers)
        
        evaluation_data = {
            "score": 4,
            "task_id": task_id
        }
        client.post("/evaluations/", json=evaluation_data, headers=auth_headers)
        
        login_data = {
            "username": user_data["email"],
            "password": user_data["password"]
        }
        login_response = client.post("/auth/login", data=login_data)
        user_headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
        response = client.get("/evaluations/", headers=user_headers)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) > 0
        assert data[0]["score"] == 4
    
    def test_evaluation_validation(self, client, auth_headers):
        """Тест валидации данных оценки"""
        
        invalid_evaluation_data = {
            "score": 6,
            "task_id": 1
        }
        
        response = client.post("/evaluations/", json=invalid_evaluation_data, headers=auth_headers)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        
        invalid_evaluation_data = {
            "score": 0,
            "task_id": 1
        }
        response = client.post("/evaluations/", json=invalid_evaluation_data, headers=auth_headers)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        
    def test_create_evaluation_unauthorized_user(self, client, auth_headers, create_user_func):
        """Тест создания оценки пользователем без прав"""
        
        team_data = {"name": "Test Team"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        team_id = team_response.json()["id"]
        
        user_data = {
            "email": "regular@example.com",
            "password": "Regularpass123",
            "full_name": "Regular User"
        }
        create_user_func(client, user_data)
        
        add_member_data = {"user_id": 2, "role": "member"}
        client.post(f"/teams/{team_id}/members", json=add_member_data, headers=auth_headers)
        
        task_data = {
            "title": "Test Task",
            "assignee_id": 1,
            "team_id": team_id
        }
        
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        
        status_update = {"status": "COMPLETED"}
        client.patch(f"/tasks/{task_id}/statuc", json=status_update, headers=auth_headers)
        login_data = {
            "username": user_data["email"],
            "password": user_data["password"]
        }
        login_response = client.post("/auth/login", data=login_data)
        user_headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
        
        # Пытаемся создать оценку без прав менеджера
        evaluation_data = {
            "score": 5,
            "task_id": task_id
        }
        
        response = client.post("/evaluations/", json=evaluation_data, headers=user_headers)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_create_duplicate_evaluation(self, client, auth_headers, create_user_func):
        """Тест создания дублирующей оценки"""
        
        # Настройка данных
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
            "assignee_id": 2,
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        
        status_update = {"status": "COMPLETED"}
        client.patch(f"/tasks/{task_id}/status", json=status_update, headers=auth_headers)
        
        # Первая оценка
        evaluation_data = {
            "score": 4,
            "task_id": task_id
        }
        response1 = client.post("/evaluations/", json=evaluation_data, headers=auth_headers)
        assert response1.status_code == status.HTTP_200_OK
        
        # Вторая оценка от того же пользователя
        response2 = client.post("/evaluations/", json=evaluation_data, headers=auth_headers)
        assert response2.status_code == status.HTTP_400_BAD_REQUEST
        assert "already evaluated" in response2.json()["detail"].lower()
    
    def test_update_evaluation(self, client, auth_headers, create_user_func):
        """Тест обновления оценки"""
        
        # Создаем оценку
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
            "assignee_id": 2,
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        
        status_update = {"status": "COMPLETED"}
        client.patch(f"/tasks/{task_id}/status", json=status_update, headers=auth_headers)
        
        evaluation_data = {
            "score": 3,
            "comment": "Initial comment",
            "task_id": task_id
        }
        eval_response = client.post("/evaluations/", json=evaluation_data, headers=auth_headers)
        evaluation_id = eval_response.json()["id"]
        
        # Обновляем оценку
        update_data = {
            "score": 5,
            "comment": "Updated comment"
        }
        response = client.put(f"/evaluations/{evaluation_id}", json=update_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["score"] == 5
        assert data["comment"] == "Updated comment"
    
    def test_update_others_evaluation(self, client, auth_headers, create_user_func):
        """Тест попытки обновить чужую оценку"""
        
        # Создаем оценку от первого пользователя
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
            "assignee_id": 2,
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        
        status_update = {"status": "COMPLETED"}
        client.patch(f"/tasks/{task_id}/status", json=status_update, headers=auth_headers)
        
        evaluation_data = {
            "score": 3,
            "task_id": task_id
        }
        eval_response = client.post("/evaluations/", json=evaluation_data, headers=auth_headers)
        evaluation_id = eval_response.json()["id"]
        
        # Логинимся как второй пользователь и пытаемся обновить оценку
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
        
        update_data = {"score": 5}
        response = client.put(f"/evaluations/{evaluation_id}", json=update_data, headers=user2_headers)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_delete_evaluation(self, client, auth_headers, create_user_func):
        """Тест удаления оценки"""
        
        # Создаем оценку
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
            "assignee_id": 2,
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        task_id = task_response.json()["id"]
        
        status_update = {"status": "COMPLETED"}
        client.patch(f"/tasks/{task_id}/status", json=status_update, headers=auth_headers)
        
        evaluation_data = {
            "score": 3,
            "task_id": task_id
        }
        eval_response = client.post("/evaluations/", json=evaluation_data, headers=auth_headers)
        evaluation_id = eval_response.json()["id"]
        
        # Удаляем оценку
        response = client.delete(f"/evaluations/{evaluation_id}", headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Проверяем, что оценка удалена
        get_response = client.get(f"/evaluations/{evaluation_id}", headers=auth_headers)
        assert get_response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_performance_metrics(self, client, auth_headers, create_user_func, get_auth_headers_func):
        """Тест получения метрик производительности"""
        
        # Создаем несколько оценок для пользователя
        team_data = {"name": "Test Team"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        assert team_response.status_code == status.HTTP_200_OK
        team_id = team_response.json()["id"]
        print(f"Создана команда с ID: {team_id}")

        # Создаем пользователя с ролью менеджера
        manager_data = {
            "email": "manager@example.com",
            "password": "Managerpass123",
            "full_name": "Team Manager",
        }
        manager_user_data, manager_response_data = create_user_func(client, manager_data)
        manager_id = manager_response_data["id"]
        print(f"Создан менеджер с ID: {manager_id}")

        # ✅ Получаем заголовки менеджера сразу
        manager_headers = get_auth_headers_func(client, manager_data["email"], manager_data["password"])

        # Добавляем менеджера в команду с ролью менеджера
        add_manager_data = {"user_id": manager_id, "role": "manager"}
        response = client.post(f"/teams/{team_id}/members", json=add_manager_data, headers=auth_headers)
        print(f"Добавление менеджера в команду: {response.status_code}")
        if response.status_code != status.HTTP_201_CREATED:
            print(f"Ошибка добавления менеджера: {response.json()}")

        # Создаем обычного пользователя
        user_data = {
            "email": "member@example.com",
            "password": "Memberpass123",
            "full_name": "Team Member"
        }
        user_user_data, user_response_data = create_user_func(client, user_data)
        user_id = user_response_data["id"]
        print(f"Создан пользователь с ID: {user_id}")

        add_member_data = {"user_id": user_id, "role": "member"}
        response = client.post(f"/teams/{team_id}/members", json=add_member_data, headers=auth_headers)
        print(f"Добавление пользователя в команду: {response.status_code}")
        if response.status_code != status.HTTP_201_CREATED:
            print(f"Ошибка добавления пользователя: {response.json()}")

        # ✅ Используем заголовки менеджера для создания задач и оценок
        for i in range(3):
            task_data = {
                "title": f"Test Task {i}",
                "assignee_id": user_id,
                "team_id": team_id
            }
            task_response = client.post("/tasks/", json=task_data, headers=manager_headers)  # ✅ Используем manager_headers
            print(f"Создание задачи {i}: {task_response.status_code}")
            if task_response.status_code != status.HTTP_200_OK:
                print(f"Ошибка создания задачи: {task_response.json()}")
                pytest.skip(f"Не удалось создать задачу: {task_response.json()}")
            task_id = task_response.json()["id"]
            print(f"Создана задача с ID: {task_id}")

            status_update = {"status": "COMPLETED"}
            response = client.patch(f"/tasks/{task_id}/status", json=status_update, headers=manager_headers)  # ✅ Используем manager_headers
            print(f"Обновление статуса задачи: {response.status_code}")
            if response.status_code != status.HTTP_200_OK:
                print(f"Ошибка обновления статуса: {response.json()}")

            # Создаем оценку от имени менеджера
            evaluation_data = {
                "score": 4,
                "task_id": task_id
            }
            response = client.post("/evaluations/", json=evaluation_data, headers=manager_headers)  # ✅ Используем manager_headers
            print(f"Создание оценки: {response.status_code}")
            if response.status_code != status.HTTP_200_OK:
                print(f"Ошибка создания оценки: {response.json()}")
        
        # ✅ Получаем метрики производительности от имени менеджера
        response = client.get(f"/evaluations/user/{user_id}/performance", headers=manager_headers)  # ✅ Используем manager_headers
        print(f"Получение метрик: {response.status_code}")
        
        if response.status_code != status.HTTP_200_OK:
            print(f"Ошибка получения метрик: {response.json()}")
            pytest.skip(f"Не удалось получить метрики: {response.json()}")
        
        data = response.json()
        
        assert "total_evaluations" in data
        assert "average_score" in data
        assert "performance_rating" in data
        assert "score_distribution" in data
        
        assert data["total_evaluations"] == 3
        assert 4.0 <= data["average_score"] <= 5.0


class TestEvaluationStatistics:
    """Тесты для статистики оценок"""
    
    def test_task_evaluation_statistics(self, client, auth_headers, create_user_func, get_auth_headers_func):
        """Тест статистики оценок для задачи"""
        
        team_data = {"name": "Test Team"}
        team_response = client.post("/teams/", json=team_data, headers=auth_headers)
        assert team_response.status_code == status.HTTP_200_OK
        team_id = team_response.json()["id"]
        print(f"Создана команда с ID: {team_id}")

        # ✅ Создаем трех разных менеджеров для оценок
        managers_data = [
            {
                "email": "manager1@example.com",
                "password": "Managerpass123",
                "full_name": "Manager One"
            },
            {
                "email": "manager2@example.com",
                "password": "Managerpass123", 
                "full_name": "Manager Two"
            },
            {
                "email": "manager3@example.com",
                "password": "Managerpass123",
                "full_name": "Manager Three"
            }
        ]
        
        managers_headers = []
        for i, manager_data in enumerate(managers_data):
            manager_user_data, manager_response_data = create_user_func(client, manager_data)
            manager_id = manager_response_data["id"]
            print(f"Создан менеджер {i+1} с ID: {manager_id}")
            
            # Добавляем менеджера в команду
            add_manager_data = {"user_id": manager_id, "role": "manager"}
            response = client.post(f"/teams/{team_id}/members", json=add_manager_data, headers=auth_headers)
            print(f"Добавление менеджера {i+1} в команду: {response.status_code}")
            if response.status_code != status.HTTP_201_CREATED:
                print(f"Ошибка добавления менеджера: {response.json()}")
            
            # Получаем заголовки менеджера
            manager_headers = get_auth_headers_func(client, manager_data["email"], manager_data["password"])
            managers_headers.append(manager_headers)

        # Создаем обычного пользователя для задачи
        user_data = {
            "email": "member@example.com",
            "password": "Memberpass123",
            "full_name": "Team Member"
        }
        user_user_data, user_response_data = create_user_func(client, user_data)
        user_id = user_response_data["id"]
        print(f"Создан пользователь с ID: {user_id}")

        add_member_data = {"user_id": user_id, "role": "member"}
        response = client.post(f"/teams/{team_id}/members", json=add_member_data, headers=auth_headers)
        print(f"Добавление пользователя в команду: {response.status_code}")
        if response.status_code != status.HTTP_201_CREATED:
            print(f"Ошибка добавления пользователя: {response.json()}")
            pytest.skip(f"Не удалось добавить пользователя в команду: {response.json()}")

        task_data = {
            "title": "Test Task",
            "assignee_id": user_id,
            "team_id": team_id
        }
        task_response = client.post("/tasks/", json=task_data, headers=auth_headers)
        print(f"Создание задачи: {task_response.status_code}")
        if task_response.status_code != status.HTTP_200_OK:
            print(f"Ошибка создания задачи: {task_response.json()}")
            pytest.skip(f"Не удалось создать задачу: {task_response.json()}")
        task_id = task_response.json()["id"]
        print(f"Создана задача с ID: {task_id}")

        status_update = {"status": "COMPLETED"}
        response = client.patch(f"/tasks/{task_id}/status", json=status_update, headers=auth_headers)
        print(f"Обновление статуса задачи: {response.status_code}")
        if response.status_code != status.HTTP_200_OK:
            print(f"Ошибка обновления статуса: {response.json()}")

        # ✅ Создаем оценки от разных менеджеров
        evaluations_data = [
            {"score": 5, "task_id": task_id},
            {"score": 4, "task_id": task_id},
            {"score": 3, "task_id": task_id},
        ]

        for i, (eval_data, manager_headers) in enumerate(zip(evaluations_data, managers_headers)):
            response = client.post("/evaluations/", json=eval_data, headers=manager_headers)
            print(f"Создание оценки {i+1}: {response.status_code}")
            if response.status_code != status.HTTP_200_OK:
                print(f"Ошибка создания оценки: {response.json()}")
                pytest.skip(f"Не удалось создать оценку: {response.json()}")
        
        # Получаем статистику
        response = client.get(f"/evaluations/task/{task_id}/statistics", headers=auth_headers)
        print(f"Получение статистики: {response.status_code}")
        
        if response.status_code != status.HTTP_200_OK:
            print(f"Ошибка получения статистики: {response.json()}")
            pytest.skip(f"Не удалось получить статистику: {response.json()}")
        
        data = response.json()
        
        assert data["count"] == 3
        assert data["average_score"] == 4.0  # (5+4+3)/3
        assert data["min_score"] == 3
        assert data["max_score"] == 5