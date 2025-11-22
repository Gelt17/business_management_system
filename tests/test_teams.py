from fastapi import status

class TestTeams:
    """Тесты для функционала команд"""
    
    def test_create_team(self, client, auth_headers):
        """Тест создания команды"""
        
        team_data = {
            "name": "Test Team",
            "description": "Test team description"
        }
        
        response = client.post("/teams/", json=team_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["name"] == team_data["name"]
        assert data["description"] == team_data["description"]
        assert "id" in data
        assert "created_by" in data
    
    def test_get_my_teams(self, client, auth_headers):
        """Тест получения списка команд пользователя"""
        
        team_data = {
            "name": "Test Team", 
            "description": "Test team description"
        }
        client.post("/teams/", json=team_data, headers=auth_headers)
        
        response = client.get("/teams/", headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) > 0
        assert data[0]["name"] == team_data["name"]
        
    def test_get_team_by_id(self, client, auth_headers):
        """Тест получения команды по ID"""
        
        team_data = {"name": "Test Team", "description": "Test team description"}
        create_response = client.post("/teams/", json=team_data, headers=auth_headers)
        
        team_id = create_response.json()["id"]
        
        response = client.get(f"/teams/{team_id}", headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["id"] == team_id
        assert data["name"] == team_data["name"]
        assert "members" in data
    
    def test_update_team(self, client, auth_headers):
        """Тест обновления команды"""
        
        team_data = {"name": "Test Team", "description": "Test team description"}
        
        create_response = client.post("/teams/", json=team_data, headers=auth_headers)
        team_id = create_response.json()["id"]
        
        update_data = {
            "name": "Updated Team Name",
            "description": "Updated description"
        }
        response = client.put(f"/teams/{team_id}", json=update_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["name"] == update_data["name"]
        assert data["description"] == update_data["description"]
    
    def test_add_member_to_team(self, client, auth_headers, create_user_func):
        """Тест добавления участника в команду"""
        
        team_data = {"name": "Test Team"}
        create_response = client.post("/teams/", json=team_data, headers=auth_headers)
        
        team_id = create_response.json()["id"]
        
        user_data = {
            "email": "member@example.com",
            "password": "Memberpass123",
            "full_name": "Team Member"
        }
        create_user_func(client, user_data)
        
        add_member_data = {"user_id": 2, "role": "member"}
        
        response = client.post(f"/teams/{team_id}/members", json=add_member_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_access_team_without_membership(self, client, auth_headers, create_user_func):
        """Тест доступа к команде без членства"""
        
        team_data = {"name": "Test Team"}
        create_response = client.post("/teams/", json=team_data, headers=auth_headers)
        team_id = create_response.json()["id"]
        
        user2_data ={"email": "user2@example.com",
            "password": "User2pass123",
            "full_name": "Second User"}
        
        create_user_func(client, user2_data)
        
        login_data = {"username": user2_data["email"],
            "password": user2_data["password"]}
        login_response = client.post("/auth/login", data=login_data)
        user2_headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
        
        response = client.get(f"/teams/{team_id}", headers=user2_headers)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN