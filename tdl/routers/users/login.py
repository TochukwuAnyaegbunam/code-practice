from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from tdl.database import get_async_database
from tdl.schemas.users.token_response import TokenResponse
from tdl.schemas.users.user_login import UserLogin
from tdl.services.users import auth_service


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
