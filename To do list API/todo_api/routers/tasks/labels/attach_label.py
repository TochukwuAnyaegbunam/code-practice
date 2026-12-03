from typing import Annotated
from fastapi import APIRouter, Path

from todo_api.routers.tasks.dependencies import CurrentUser, DatabaseSession
from todo_api.schemas.labels import LabelResponse
from todo_api.services.tasks.labels.attach_label import (
    attach_label as attach_label_service,
)

router = APIRouter()

@router.put(
    "/{task_id}/labels/{label_id}",
    response_model=LabelResponse,
)
async def attach_label(
    task_id: Annotated[int, Path(gt=0)],
    label_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await attach_label_service(
        database=database,
        task_id=task_id,
        label_id=label_id,
        current_user=current_user,
    )