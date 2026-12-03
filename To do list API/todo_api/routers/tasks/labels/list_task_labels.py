from typing import Annotated
from fastapi import APIRouter, Path, Query

from todo_api.routers.tasks.dependencies import CurrentUser, DatabaseSession
from todo_api.schemas.labels import LabelListResponse
from todo_api.services.tasks.labels.list_task_labels import (
    list_task_labels as list_task_labels_service,
)

router = APIRouter()

@router.get(
    "/{task_id}/labels",
    response_model=LabelListResponse,
)
async def list_task_labels(
    task_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await list_task_labels_service(
        database=database,
        task_id=task_id,
        current_user=current_user,
        limit=limit,
        offset=offset,
    )