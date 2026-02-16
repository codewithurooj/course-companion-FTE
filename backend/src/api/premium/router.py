"""Premium sub-router — all /premium/* endpoints require Pro+ subscription."""
from fastapi import APIRouter

from src.api.premium.adaptive_path import router as adaptive_path_router
from src.api.premium.usage import router as usage_router
from src.api.premium.assess import router as assess_router

premium_router = APIRouter()
premium_router.include_router(adaptive_path_router)
premium_router.include_router(usage_router)
premium_router.include_router(assess_router)
