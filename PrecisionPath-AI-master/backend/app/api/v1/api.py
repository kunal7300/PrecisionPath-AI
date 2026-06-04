from fastapi import APIRouter
from .endpoints import auth, users, scans, billing

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(scans.router, prefix="/scans", tags=["scans"])
api_router.include_router(billing.router, prefix="/billing", tags=["billing"])
