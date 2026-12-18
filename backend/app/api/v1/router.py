from fastapi import APIRouter

from app.api.v1 import applications, auth, reminders, resumes, stats

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(auth.me_router)
api_router.include_router(applications.router)
api_router.include_router(reminders.router)
api_router.include_router(resumes.router)
api_router.include_router(stats.router)
