from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

class Base(DeclarativeBase):
    """Базовый класс для всех моделей"""
    pass

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

SessionLocal=sessionmaker(autocommit=False, autoflush=False, bind=engine)

metadata = Base.metadata

def get_db():
    """Зависимость для получения сессии БД"""
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()