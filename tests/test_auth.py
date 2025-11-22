from fastapi import status

class TestAuth:
    """Тесты для аутентификации"""
    
    def test_register_success(self, client, test_user_data):
        """Тест успешной регистрации"""
        
        response = client.post("/auth/register", json=test_user_data)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["email"] == test_user_data["email"]
        assert data["full_name"] == test_user_data["full_name"]
        assert "id" in data
        assert "hashed_password" not in data
    
    
    def test_register_duplicate_email(self, client, test_user_data):
        """Тест регистрации с существующим email"""
        response1 = client.post("/auth/register", json=test_user_data)
        assert response1.status_code == status.HTTP_200_OK
        
        response2 = client.post("/auth/register", json=test_user_data)
        
        assert response2.status_code == status.HTTP_400_BAD_REQUEST
        assert "already registered" in response2.json()["detail"].lower()
        
        
    def test_register_invalid_email(self, client):
        """Тест регистрации с некорректным email"""
        
        invalid_data = {
            "email": "invalid-email",
            "password": "password123",
            "full_name": "Test User"
        }
        response = client.post("auth/register", json=invalid_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    
    def test_login_success(self, client, created_test_user):
        """Тест успешного входа"""
        
        login_data = {
            "username": created_test_user["email"],
            "password": created_test_user["password"]
        }
        
        response = client.post("/auth/login", data=login_data)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_wrong_password(self, client, created_test_user):
        """Тест входа с неправильным паролем"""
                
        login_data = {
            "username": created_test_user["email"],
            "password": "wrongpassword"
        }
        
        response = client.post("/auth/login", data=login_data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "incorrect" in response.json()["detail"].lower()
    
    def test_login_nonexistent_user(self, client):
        """Тест входа несуществующего пользователя"""
        login_data ={
            "username": "nonexistent@example.com",
            "password": "password123"
        }
        
        response = client.post("/auth/login", data=login_data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
    def test_refresh_token_success(self, client, created_test_user):
        """Тест успешного обновления токена"""
        
        login_data = {
            "username": created_test_user["email"],
            "password": created_test_user["password"]
        }
        
        login_response = client.post("/auth/login", data=login_data)
        assert login_response.status_code == status.HTTP_200_OK
        refresh_token = login_response.json()["refresh_token"]
        
        response = client.post("/auth/refresh", json={"refresh_token": refresh_token})
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert "access_token" in data
        assert "refresh_token" in data
        
    
    def test_refresh_token_invalid(self, client):
        """Тест обновления с невалидным токеном"""
        
        response = client.post("/auth/refresh", json={"refresh_token": "invalid_token"})
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_protected_endpoint_with_token(self, client, auth_headers):
        """Тест доступа к защищенному эндпоинту с валидным токеном"""
        
        response = client.get("/protected", headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_protected_endpoint_without_token(self, client):
        """Тест доступа к защищенному эндпоинту без токена"""
        
        response = client.get("/protected")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_protected_endpoint_invalid_token(self, client):
        """Тест доступа к защищенному эндпоинту с невалидным токеном"""
        
        headers = {"Authorization": "Bearer invalid_token"}
        response = client.get("/protected", headers=headers)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED