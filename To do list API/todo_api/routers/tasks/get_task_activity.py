from typing import Annotated

from fastapi import APIRouter, Path, Query

from todo_api.schemas.activity import ActivityLogPage, ActivityLogQuery
from todo_api.services.activity.get_task_activity import (
    get_task_activity as get_task_activity_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.get(
    "/{task_id}/activity",
    response_model=ActivityLogPage,
)
async def get_task_activity(
    task_id: Annotated[int, Path(gt=0)],
    query: Annotated[ActivityLogQuery, Query()],
    database: DatabaseSession,
    current_user: CurrentUser,
) -> ActivityLogPage:
    return await get_task_activity_service(
        database=database,
        task_id=task_id,
        current_user=current_user,
        query=query,
    )