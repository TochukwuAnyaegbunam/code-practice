from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from tdl.authentication import get_current_user
from tdl.database import get_async_database
from tdl.models.user import User
from tdl.schemas.users.profile_update import ProfileUpdate
from tdl.schemas.users.profile_response import ProfileResponse
from tdl.services.users import user_service


router = APIRouter()


@router.patch("/me", response_model=ProfileResponse)
async def update_my_profile(
    profile_data: ProfileUpdate,
    database: AsyncSession = Depends(get_async_database),
    current_user: User = Depends(get_current_user),
):
    return await user_service.update_profile(
        database=database,
        current_user=current_user,
        profile_data=profile_data,
    )
