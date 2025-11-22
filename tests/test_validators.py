import pytest
from datetime import datetime, timedelta
from fastapi import status

from app.utils.validators import custom_validators, business_validators, data_validators

class TestValidators:
    """Тесты для валидаторов"""
    
    def test_validate_email_success(self):
        """Тест успешной валидации email"""
        
        valid_email = [
            "test@example.com",
            "user.name@domain.co.uk",
            "user+tag@example.org"
        ]
        
        for email in valid_email:
            result = custom_validators.validate_email(email)
            assert result == email
    
    def test_validate_email_failure(self):
        """Тест неудачной валидации email"""
        
        invalid_emails = [
            "invalid-email",
            "user@",
            "@domain.com",
            "user@.com"
        ]
        
        for email in invalid_emails:
            with pytest.raises(ValueError):
                custom_validators.validate_email(email)
    
    def test_validate_password_success(self):
        """Тест успешной валидации пароля"""
        
        valid_passwords = [
            "Password123",
            "StrongPass1",
            "VeryStrongPassword123"
        ]
        
        for password in valid_passwords:
            result = custom_validators.validate_password(password)
            assert result == password
    
    def test_validate_password_failure(self):
        """Тест неудачной валидации пароля"""
        
        invalid_password = [
            "short",          
            "nouppercase123", 
            "NOLOWERCASE123", 
            "NoDigitsHere",  
            "12345678"   
        ]
        
        for password in invalid_password:
            with pytest.raises(ValueError):
                custom_validators.validate_password(password)
    
    def test_validate_team_name_success(self):
        """Тест успешной валидации названия команды"""
        
        valid_names = [
            "Development Team",
            "QA",
            "Marketing Department 2024"
        ]
        
        for name in valid_names:
            result = business_validators.validate_team_name(name)
            assert result == name.strip()
    
    def test_validate_team_name_failure(self):
        """Тест неудачной валидации названия команды"""
        
        invalid_names = [
            "A",  
            "X" * 101,  
            "Team@2024",  
            "Team#1" 
        ]

        for name in invalid_names:
            with pytest.raises(ValueError):
                business_validators.validate_team_name(name)
    
    def test_validate_date_range_success(self):
        """Тест успешной валидации диапазона дат"""
        
        start = datetime.now()
        end = start + timedelta(hours=1)
        
        result = custom_validators.validate_date_range(start, end)
        assert result is True
    
    def test_validate_date_range_failure(self):
        """Тест неудачной валидации диапазона дат"""
        start = datetime.now()
        end = start - timedelta(hours=1)
        
        with pytest.raises(ValueError):
            custom_validators.validate_date_range(start, end)
    
    def test_validate_evaluation_score_success(self):
        """Тест успешной валидации оценки"""
        
        valid_score = [1, 2, 3, 4, 5]
        for score in valid_score:
            result = business_validators.validate_evaluation_score(score)
            assert result == score
    
    def test_validate_evalution_score_failure(self):
        """Тест неудачной валидации оценки"""
        
        invalid_scores = [0, 6, -1, 10]
        
        for score in invalid_scores:
            with pytest.raises(ValueError):
                business_validators.validate_evaluation_score(score)
    
    def test_validate_meeting_duration_success(self):
        """Тест успешной валидации продолжительности встречи"""
        
        start = datetime.now()
        end = start + timedelta(hours=2)
        
        result = business_validators.validate_meeting_duration(start, end)
        assert result is True
    
    def test_validate_meeting_duration_failure(self):
        """Тест неудачной валидации продолжительности встречи"""
        
        start = datetime.now()
        end = start + timedelta(minutes=10)
        
        with pytest.raises(ValueError):
            business_validators.validate_meeting_duration(start, end)
        
        end_long = start + timedelta(hours=10)
        with pytest.raises(ValueError):
            business_validators.validate_meeting_duration(start, end_long)
    
    def test_validate_pagination_params(self):
        """Тест валидации параметров пагинации"""
        
        page, page_size = data_validators.validate_pagination_params(1, 20)
        assert page == 1
        assert page_size == 20
        
        page, page_size = data_validators.validate_pagination_params(0, 1000)
        assert page == 1
        assert page_size == 100
        

class TestValidatorIntagration:
    """Тесты интеграции валидаторов с API"""
    
    def test_team_creator_validation(self, client, auth_headers):
        """Тест валидации при создании команды"""
        
        invalid_team_data = {
            "name": "T",
            "description": "Test team"
        }
        
        response = client.post("/teams/", json=invalid_team_data, headers=auth_headers)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_user_registration_validation(self, client):
        """Тест валидации при регистрации пользователя"""
        
        invalid_user_data = {
            "email": "invalid-email",
            "password": "ValidPass123",
            "full_name": "Test User"
        }
        
        response = client.post("/auth/register", json=invalid_user_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        
        invalid_user_data = {
            "email": "test@example.com",
            "password": "weak",
            "full_name": "Test User"
        }
        
        response = client.post("/auth/register", json=invalid_user_data)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT