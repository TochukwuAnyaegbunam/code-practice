from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from tdl.authentication import get_current_user
from tdl.database import get_async_database
from tdl.models.user import User
from tdl.schemas.users.password_change import PasswordChange
from tdl.services.users import password_service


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
