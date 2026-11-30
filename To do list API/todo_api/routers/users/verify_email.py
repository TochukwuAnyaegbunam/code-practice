from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from todo_api.database import get_async_database
from todo_api.services.users import user_service


router = APIRouter()


@router.get("/verify-email")
async def verify_email(
    token: str,
    database: AsyncSession = Depends(get_async_database),
):
    verified_now = await user_service.verify_email(
        database=database,
        token=token,
    )

    return {
        "message": (
            "Your email has been verified"
            if verified_now
            else "Your email has already been verified"
        )
    }
