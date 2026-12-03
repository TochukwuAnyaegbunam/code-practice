from typing import Annotated

from fastapi import APIRouter, Path, Query

from todo_api.routers.tasks.dependencies import CurrentUser, DatabaseSession
from todo_api.schemas.tasks.subtask_list_response import SubtaskListResponse
from todo_api.services.tasks.subtasks.list_subtasks import (
    list_subtasks as list_subtasks_service,
)

router = APIRouter()

@router.get(
    "/{parent_task_id}/subtasks",
    response_model=SubtaskListResponse,
)
async def list_subtasks(
    parent_task_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await list_subtasks_service(
        database=database,
        parent_task_id=parent_task_id,
        current_user=current_user,
        limit=limit,
        offset=offset,
    )