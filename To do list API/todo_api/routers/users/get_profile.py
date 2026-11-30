from fastapi import APIRouter, Depends
from todo_api.authentication import get_current_user
from todo_api.models.user import User
from todo_api.schemas.users.profile_response import ProfileResponse
from todo_api.services.users import user_service


router = APIRouter()


@router.get("/me", response_model=ProfileResponse)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return await user_service.get_profile(
        current_user=current_user,
    )
