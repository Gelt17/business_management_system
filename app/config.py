import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv


if os.getenv("ENVIRONMENT") != "testing":
    load_dotenv()

class Settings(BaseSettings):
    """Настройки приложения"""
    
    
    APP_NAME: str = "Business Management System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    
    
    DATABASE_URL: str = "sqlite:///./business_management.db"
    
    
    SECRET_KEY: str = "RwBv1PYmgC1odxo8AUzRfVTR-sGqYxUGE7x_EOiRq7g"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 дней
    
   
    ALLOWED_HOSTS: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000"
    
    DEFAULT_PAGE_SIZE: int = 1
    MAX_PAGE_SIZE: int = 100
    
    class Config:
        env_file = ".env"
        case_sensitive = True

def get_settings() -> Settings:
    """Фабрика для получения настроек в зависимости от окружения"""
    env = os.getenv("ENVIRONMENT", "development")
    
    if env == "testing":
        return Settings(
            ENVIRONMENT="testing",
            DATABASE_URL="sqlite:///./test_business_management.db",
            SECRET_KEY="test-secret-key",
            DEBUG=True
        )
    elif env == "production":
        return Settings(
            ENVIRONMENT="production",
            DEBUG=False,
            DATABASE_URL=os.getenv("DATABASE_URL", "sqlite:///./business_management.db"),
            SECRET_KEY=os.getenv("SECRET_KEY", "RwBv1PYmgC1odxo8AUzRfVTR-sGqYxUGE7x_EOiRq7g")
        )
    else:
        return Settings(
            ENVIRONMENT="development",
            DEBUG=True,
            DATABASE_URL=os.getenv("DATABASE_URL", "sqlite:///./dev_business_management.db")
        )


settings = get_settings()