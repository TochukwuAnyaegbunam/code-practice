from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from todo_api.database import get_async_database
from todo_api.schemas.users.token_response import TokenResponse
from todo_api.schemas.users.user_login import UserLogin
from todo_api.services.users import auth_service


router = APIRouter()


@router.post("/login", response_model=TokenResponse)
async def user_login(
    login_data: UserLogin,
    database: AsyncSession = Depends(get_async_database),
):
    return await auth_service.login(
        database=database,
        login_data=login_data,
    )
