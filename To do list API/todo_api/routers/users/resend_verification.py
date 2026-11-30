from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from todo_api.database import get_async_database
from todo_api.schemas.users.user_login import UserLogin
from todo_api.services.users import user_service


router = APIRouter()


@router.post("/resend-verification")
async def resend_verification(
    login_data: UserLogin,
    database: AsyncSession = Depends(get_async_database),
):
    email_sent = await user_service.resend_verification(
        database=database,
        login_data=login_data,
    )

    return {
        "message": (
            "A verification email has been sent"
            if email_sent
            else "Your email is already verified"
        )
    }
