import sys
import os

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base, SessionLocal, engine
from app.models import User, UserRole
from datetime import datetime

def create_simple_test_user():
    """Создание тестового пользователя с ролью администратора"""
    db = SessionLocal()
    
    try:
        # Проверяем, существует ли пользователь
        existing_user = db.query(User).filter(User.email == "test@example.com").first()
        if existing_user:
            print(f"✅ Тестовый пользователь уже существует: {existing_user.email}")
            # Обновляем роль на администратора
            existing_user.role = UserRole.ADMIN
            db.commit()
            print(f"✅ Роль пользователя обновлена на: {existing_user.role.value}")
        else:
            # Создаем пользователя напрямую через SQLAlchemy
            from app.utils.security import get_password_hash
            
            user = User(
                email="test@example.com",
                hashed_password=get_password_hash("Testpass123"),
                full_name="Test User",
                role=UserRole.ADMIN,  # ИЗМЕНИЛИ НА ADMIN
                is_active=True,
                created_at=datetime.now()
            )
            
            db.add(user)
            db.commit()
            db.refresh(user)
            print(f"✅ Создан тестовый пользователь: {user.email} с ролью: {user.role.value}")
        
        # Получаем пользователя (нового или существующего)
        user = db.query(User).filter(User.email == "test@example.com").first()
        
        # Создаем тестовую команду если ее нет
        from app.models import Team, UserTeam, TeamRole
        
        existing_team = db.query(Team).filter(Team.name == "Development Team").first()
        if not existing_team:
            team = Team(
                name="Development Team",
                description="Команда разработки",
                created_by=user.id
            )
            db.add(team)
            db.commit()
            db.refresh(team)
            print(f"✅ Создана тестовая команда: {team.name}")
            
            # Добавляем пользователя в команду как администратора
            user_team = UserTeam(
                user_id=user.id,
                team_id=team.id,
                role=TeamRole.ADMIN
            )
            db.add(user_team)
            db.commit()
            print(f"✅ Пользователь добавлен в команду как администратор")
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
    print("🔄 Создание таблиц...")
    Base.metadata.create_all(bind=engine)
    
    print("🔄 Создание тестового пользователя...")
    create_simple_test_user()
    print("✅ Тестовые данные готовы!")
    