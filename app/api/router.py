from fastapi import APIRouter
from app.api.v1.endpoints import health, users, ocr, files

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(users.router)
api_router.include_router(ocr.router)
api_router.include_router(files.router)