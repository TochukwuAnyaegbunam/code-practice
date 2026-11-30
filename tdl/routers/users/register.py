from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from tdl.database import get_async_database
from tdl.schemas.users.user_request import UserRequest
from tdl.schemas.users.user_response import UserResponse
from tdl.services.users import user_service


router = APIRouter()


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_user(
    user_data: UserRequest,
    database: AsyncSession = Depends(get_async_database),
):
    return await user_service.register(
        database=database,
        user_data=user_data,
    )
