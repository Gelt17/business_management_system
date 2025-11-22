from fastapi import status

class TestUsers:
    """Тесты для операций с пользователями"""
    
    def test_get_current_user_profile(self, client, auth_headers):
        """Тест получения профиля текущего пользователя"""
        
        response = client.get("/protected", headers=auth_headers)
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert "message" in data
        assert "user" in data
        
    
    def test_user_crud_operations(self, client, create_user_func, get_auth_headers_func):
        """Тест полного цикла CRUD операций пользователя"""
        
        user_data = {
            "email": "crud_test@example.com",
            "password": "crudpassword123",
            "full_name": "CRUD Test User"
        }
        
        request_data, response_data = create_user_func(client, user_data)
        
        assert response_data["email"] == user_data["email"]
        assert response_data["full_name"] == user_data["full_name"]
        
        headers = get_auth_headers_func(client, user_data["email"], user_data["password"])
        
        response = client.get("/protected", headers=headers)
        assert response.status_code == status.HTTP_200_OK