import asyncio
import sys
import os

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base, SessionLocal, engine
from app.models import User, Team, UserTeam, TeamRole
from app.crud.user import create_user, get_user_by_email
from app.schemas.user import UserCreate

def create_test_data():
    """Создание тестовых данных"""
    db = SessionLocal()
    
    try:
        # Создаем тестового пользователя если его нет
        test_user_data = UserCreate(
            email="test@example.com",
            password="Testpass123",  # Пароль меньше 72 символов
            full_name="Test User"
        )
        
        existing_user = get_user_by_email(db, test_user_data.email)
        if not existing_user:
            user = create_user(db, test_user_data)
            print(f"✅ Создан тестовый пользователь: {user.email}")
        else:
            print(f"✅ Тестовый пользователь уже существует: {existing_user.email}")
        
        # Создаем тестовую команду
        existing_team = db.query(Team).filter(Team.name == "Development Team").first()
        if not existing_team:
            team = Team(
                name="Development Team",
                description="Команда разработки",
                created_by=1
            )
            db.add(team)
            db.commit()
            db.refresh(team)
            print(f"✅ Создана тестовая команда: {team.name}")
            
            # Добавляем пользователя в команду
            user_team = UserTeam(
                user_id=1,
                team_id=team.id,
                role=TeamRole.ADMIN
            )
            db.add(user_team)
            db.commit()
            print(f"✅ Пользователь добавлен в команду")
        else:
            print(f"✅ Тестовая команда уже существует: {existing_team.name}")
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    # Создаем таблицы если их нет
    Base.metadata.create_all(bind=engine)
    
    print("🔄 Создание тестовых данных...")
    create_test_data()
    print("✅ Тестовые данные готовы!")