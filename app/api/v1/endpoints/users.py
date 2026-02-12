from fastapi import APIRouter
from app.repositories.user_repo import UserRepo
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/{user_id}")
def get_user(user_id: int):
    service = UserService(UserRepo())
    return service.get_profile(user_id)

