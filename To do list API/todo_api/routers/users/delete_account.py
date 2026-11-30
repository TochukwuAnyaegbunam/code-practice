from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import get_current_user
from todo_api.database import get_async_database
from todo_api.models.user import User
from todo_api.schemas.users.account_deletion import AccountDeletion
from todo_api.services.users.account_service.delete_account import delete_account


router = APIRouter()


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_my_account(
    account_data: AccountDeletion,
    database: AsyncSession = Depends(get_async_database),
    current_user: User = Depends(get_current_user),
):
    await delete_account(
        database=database,
        current_user=current_user,
        account_data=account_data,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)