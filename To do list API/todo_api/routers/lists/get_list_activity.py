from typing import Annotated

from fastapi import APIRouter, Path, Query

from todo_api.schemas.activity import ActivityLogPage, ActivityLogQuery
from todo_api.services.activity.get_list_activity import (
    get_list_activity as get_list_activity_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.get(
    "/{list_id}/activity",
    response_model=ActivityLogPage,
)
async def get_list_activity(
    list_id: Annotated[int, Path(gt=0)],
    query: Annotated[ActivityLogQuery, Query()],
    database: DatabaseSession,
    current_user: CurrentUser,
) -> ActivityLogPage:
    return await get_list_activity_service(
        database=database,
        list_id=list_id,
        current_user=current_user,
        query=query,
    )