from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import get_current_user
from todo_api.database import get_async_database
from todo_api.models.user import User
from todo_api.schemas.lists.list_summary_response import ListSummaryResponse
from todo_api.services.lists.get_list_summary import (
    get_list_summary as get_list_summary_service,
)


router = APIRouter()


@router.get(
    "/{list_id}/summary",
    response_model=ListSummaryResponse,
)
async def get_list_summary(
    list_id: Annotated[int, Path(gt=0)],
    database: Annotated[
        AsyncSession,
        Depends(get_async_database),
    ],
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
):
    return await get_list_summary_service(
        database=database,
        list_id=list_id,
        current_user=current_user,
    )