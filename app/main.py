from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqladmin import Admin

from app.api.routes import auth, users, teams, tasks, evaluations, meetings, calendar
from app.admin.views import UserAdmin, TeamAdmin, TaskAdmin, MeetingAdmin, EvaluationAdmin, UserTeamAdmin
from app.auth.backend import get_current_user
from app.config import settings
from app.database import Base, engine, SessionLocal

# Создаем приложение
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG
)

# Создаем админ-панель
admin = Admin(app, engine, base_url="/admin")

# Регистрируем модели в админке
admin.add_view(UserAdmin)
admin.add_view(TeamAdmin)
admin.add_view(TaskAdmin)
admin.add_view(MeetingAdmin)
admin.add_view(EvaluationAdmin)
admin.add_view(UserTeamAdmin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_HOSTS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(teams.router)
app.include_router(tasks.router)
app.include_router(meetings.router)
app.include_router(evaluations.router)
app.include_router(calendar.router)


from app.frontend.routes import router as frontend_router

app.include_router(frontend_router)

@app.get("/")
def read_root():
    return {"message": "Business Management System API"}

@app.get("/health")
def health_check():
    return {"status": "health"}

@app.get("/protected")
def protected_route(current_user = Depends(get_current_user)):
    return {"message": "This is a protected route", "user": current_user.email}

Base.metadata.create_all(bind=engine)