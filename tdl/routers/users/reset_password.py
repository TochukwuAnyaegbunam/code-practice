from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from tdl.database import get_async_database
from tdl.schemas.users.password_reset_confirmation import PasswordResetConfirmation
from tdl.services.users import password_service


router = APIRouter()


@router.post("/reset-password")
async def confirm_password_reset(
    reset_data: PasswordResetConfirmation,
    database: AsyncSession = Depends(get_async_database),
):
    await password_service.confirm_password_reset(
        database=database,
        reset_data=reset_data,
    )

    return {
        "message": "Password reset successfully. Please log in again."
    }
