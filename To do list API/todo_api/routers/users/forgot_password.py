from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from todo_api.database import get_async_database
from todo_api.schemas.users.password_reset_request import PasswordResetRequest
from todo_api.services.users import password_service


router = APIRouter()


@router.post("/forgot-password")
async def request_password_reset(
    reset_data: PasswordResetRequest,
    database: AsyncSession = Depends(get_async_database),
):
    await password_service.request_password_reset(
        database=database,
        reset_data=reset_data,
    )

    return {
        "message": (
            "If an eligible account exists for this email, "
            "a password reset link will be sent."
        )
    }
