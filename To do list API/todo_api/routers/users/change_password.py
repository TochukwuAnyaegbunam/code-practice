from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from todo_api.authentication import get_current_user
from todo_api.database import get_async_database
from todo_api.models.user import User
from todo_api.schemas.users.password_change import PasswordChange
from todo_api.services.users import password_service


router = APIRouter()


@router.post("/change-password")
async def change_password(
    password_data: PasswordChange,
    database: AsyncSession = Depends(get_async_database),
    current_user: User = Depends(get_current_user),
):
    await password_service.change_password(
        database=database,
        current_user=current_user,
        password_data=password_data,
    )

    return {
        "message": "Password changed successfully. Please log in again."
    }
