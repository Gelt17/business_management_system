from fastapi import status

class TestUsersEndpoints:
    """Тесты для эндпоинтов пользователей"""
    
    def test_get_current_user_profile(self, client, auth_headers):
        """Тест получения профиля текущего пользователя"""
        
        response = client.get("/users/me", headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert "email" in data
        assert "full_name" in data
        assert "id" in data
        assert "is_active" in data
    
    def test_update_current_user_profile(self, client, auth_headers, created_test_user):
        """Тест обновления профиля пользователя"""
        
        update_data = {
            "full_name": "Updated Test User",
            "email": "updated@example.com"
        }
        
        response = client.put("/users/me", json=update_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["full_name"] == update_data["full_name"]
        assert data["email"] == update_data["email"]
        
    def test_update_user_password(self, client, auth_headers):
        """Тест обновления пароля пользователя"""
        update_user = {
            "password": "newpassword123"
        }
        
        response = client.put("/users/me", json=update_user, headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        
        login_data = {
            "username": "test@example.com",
            "password": "newpassword123"
        }

        login_response = client.post("/auth/login", data=login_data)
        assert login_response.status_code == status.HTTP_200_OK
    
    def test_delete_current_user_account(self, client, auth_headers):
        """Тест удаления аккаунта пользователя"""
        
        response = client.delete("/users/me", headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert "message" in data
        assert "user_id" in data
        
        login_data = {
            "username": "test@example.com",
            "password": "testpass123"
        }
        
        login_response = client.post("/auth/login", data=login_data)
        assert login_response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_get_user_by_id_unauthorized(self, client, auth_headers):
        """Тест получения пользователя по ID без прав менеджера"""
        response = client.get("/users/1", headers=auth_headers)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_access_without_auth(self, client):
        """Тест доступа к эндпоинтам без аутентификации"""
        response = client.get("/users/me")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        response = client.put("/users/me")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        response = client.delete("/users/me")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED