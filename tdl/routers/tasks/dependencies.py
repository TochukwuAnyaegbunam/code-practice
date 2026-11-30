from typing import Annotated
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from tdl.authentication import get_current_user
from tdl.database import get_async_database
from tdl.models.user import User


DatabaseSession = Annotated[AsyncSession, Depends(get_async_database)]
CurrentUser = Annotated[User, Depends(get_current_user)]
