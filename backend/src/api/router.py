"""
Main API router that includes all sub-routers.
"""
from fastapi import APIRouter

from src.api.health import router as health_router
from src.api.courses import router as courses_router
from src.api.chapters import router as chapters_router
from src.api.navigation import router as navigation_router
from src.api.quiz import router as quiz_router
from src.api.progress import router as progress_router
from src.api.search import router as search_router
from src.api.access import router as access_router
from src.api.chatgpt_schema import router as chatgpt_schema_router
from src.api.premium.router import premium_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["Health"])
api_router.include_router(courses_router)
api_router.include_router(chapters_router)
api_router.include_router(navigation_router)
api_router.include_router(quiz_router)
api_router.include_router(progress_router)
api_router.include_router(search_router)
api_router.include_router(access_router)
api_router.include_router(chatgpt_schema_router, tags=["ChatGPT"])
api_router.include_router(premium_router, prefix="/premium", tags=["Premium"])
