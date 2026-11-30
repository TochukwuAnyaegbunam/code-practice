from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from todo_api.authentication import get_current_user
from todo_api.database import get_async_database
from todo_api.models.user import User
from todo_api.services.users import avatar_service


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
