from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from todo_api.database import get_async_database
from todo_api.schemas.users.account_reactivation import AccountReactivation
from todo_api.services.users.account_service.reactivate_account import reactivate_account


router = APIRouter()


@router.post("/reactivate")
async def reactivate_my_account(
    account_data: AccountReactivation,
    database: AsyncSession = Depends(get_async_database),
):
    await reactivate_account(
        database=database,
        account_data=account_data,
    )

    return {
        "message": "Your account is active. Please log in."
    }
