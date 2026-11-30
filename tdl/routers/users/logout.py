from fastapi import APIRouter, Depends, Response, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from tdl.authentication import bearer_auth, get_current_user
from tdl.database import get_async_database
from tdl.services.users import auth_service


router = APIRouter()


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_user)],
)
async def logout_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_auth),
    database: AsyncSession = Depends(get_async_database),
):
    await auth_service.logout(
        database=database,
        token=credentials.credentials,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
