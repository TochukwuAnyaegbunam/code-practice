from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import get_current_user
from todo_api.database import get_async_database
from todo_api.models.user import User


DatabaseSession = Annotated[
    AsyncSession,
    Depends(get_async_database),
]

CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]