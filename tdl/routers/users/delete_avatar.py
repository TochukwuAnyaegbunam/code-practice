from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from tdl.authentication import get_current_user
from tdl.database import get_async_database
from tdl.models.user import User
from tdl.services.users import avatar_service


router = APIRouter()


@router.delete(
    "/me/avatar",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_my_avatar(
    database: AsyncSession = Depends(get_async_database),
    current_user: User = Depends(get_current_user),
):
    await avatar_service.delete_avatar(
        database=database,
        current_user=current_user,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
