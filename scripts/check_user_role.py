import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.models import User

def check_user_role():
    """Проверка роли пользователя"""
    db = SessionLocal()
    
    try:
        user = db.query(User).filter(User.email == "test@example.com").first()
        if user:
            print(f"👤 Пользователь: {user.email}")
            print(f"📋 Роль: {user.role.value}")
            print(f"👤 Имя: {user.full_name}")
            print(f"✅ Активен: {user.is_active}")
        else:
            print("❌ Пользователь не найден")
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    check_user_role()