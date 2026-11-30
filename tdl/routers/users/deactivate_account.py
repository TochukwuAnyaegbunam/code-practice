from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from tdl.authentication import get_current_user
from tdl.database import get_async_database
from tdl.models.user import User
from tdl.schemas.users.account_deactivation import AccountDeactivation
from tdl.services.users.account_service.deactivate_account import deactivate_account


router = APIRouter()


@router.post("/me/deactivate",status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_my_account(
    account_data: AccountDeactivation,
    database: AsyncSession = Depends(get_async_database),
    current_user: User = Depends(get_current_user),
):
    await deactivate_account(
        database=database,
        current_user=current_user,
        account_data=account_data,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
