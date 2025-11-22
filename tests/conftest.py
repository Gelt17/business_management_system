import pytest
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ["ENVIRONMENT"] = "testing"

from app.main import app
from app.database import Base, get_db

TEST_DATABASE_URL = "sqlite:///./test_business_management.db"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

TestingSessionLocal = sessionmaker(autoflush=False, bind=engine, autocommit=False)

@pytest.fixture(scope="function")
def db_session():
    """Создает свежую базу данных для каждого теста"""

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db_session):
    """Фикстура для тестового клиента"""
    
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    
    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()

@pytest.fixture
def test_user_data():
    """Данные тестового пользователя"""
    
    return {
            "email": "test@example.com",
        "password": "Testpass123",
        "full_name": "Test User"
        }

@pytest.fixture
def auth_headers(client, created_test_user):
    """Фикстура для заголовков аутентификации"""
    
    login_data = {
        "username": created_test_user["email"],
        "password": created_test_user["password"]
    }
    
    response = client.post("/auth/login", data=login_data)
    assert response.status_code == 200
    token_data = response.json()
    
    return {"Authorization": f"Bearer {token_data['access_token']}"}

@pytest.fixture
def created_test_user(client, test_user_data):
    """Фикстура, которая создает пользователя и возвращает его данные"""
    
    response = client.post("/auth/register", json=test_user_data)
    assert response.status_code == 200
    return test_user_data
    
@pytest.fixture
def create_user_func():
    """Фабрика для создания пользователей с разными данными"""
    
    def _create_user(client, user_data=None):
        if user_data is None:
            user_data = {
                "email": "test@example.com",
                "password": "testpass123",
                "full_name": "Test User"
            }
        response = client.post("/auth/register", json=user_data)
        if response.status_code != 200:
            error_detail = response.json().get('detail', 'Unknown error')
            print(f"Ошибка создания пользователя {user_data.get('email')}: {response.status_code} - {error_detail}")
            # ✅ Возвращаем данные даже при ошибке для отладки
            return user_data, {"id": None, "error": error_detail}
        return user_data, response.json()
    return _create_user

@pytest.fixture
def get_auth_headers_func():
    """Фабрика для получения заголовков аутентификации"""
    def _get_auth_headers(client, email, password):
        login_data = {
            "username": email,
            "password": password
        }
        response = client.post("/auth/login", data=login_data)
        assert response.status_code == 200
        token_data = response.json()
        return {"Authorization": f"Bearer {token_data['access_token']}"}
    return _get_auth_headers