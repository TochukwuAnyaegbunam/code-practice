from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from tdl.authentication import get_current_user
from tdl.database import get_async_database
from tdl.models.user import User
from tdl.schemas.users.profile_response import ProfileResponse
from tdl.services.users import user_service, avatar_service


router = APIRouter()


@router.put("/me/avatar", response_model=ProfileResponse)
async def upload_my_avatar(
    file: UploadFile = File(...),
    database: AsyncSession = Depends(get_async_database),
    current_user: User = Depends(get_current_user),
):
    try:
        content = await file.read(
            avatar_service.MAX_AVATAR_BYTES + 1
        )
    finally:
        await file.close()

    await avatar_service.upload_avatar(
        database=database,
        current_user=current_user,
        content=content,
    )

    return await user_service.get_profile(
        current_user=current_user,
    )
