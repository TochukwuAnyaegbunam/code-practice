from fastapi import APIRouter, Depends
from tdl.authentication import get_current_user
from tdl.models.user import User
from tdl.schemas.users.profile_response import ProfileResponse
from tdl.services.users import user_service


router = APIRouter()


@router.get("/me", response_model=ProfileResponse)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return await user_service.get_profile(
        current_user=current_user,
    )
