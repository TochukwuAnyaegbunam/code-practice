from typing import Annotated

from fastapi import APIRouter, Path, status

from todo_api.routers.tasks.dependencies import CurrentUser, DatabaseSession
from todo_api.schemas.tasks.subtask_creation import SubtaskCreate
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.services.tasks.subtasks.create_subtask import (
    create_subtask as create_subtask_service,
)

router = APIRouter()

@router.post(
    "/{parent_task_id}/subtasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_subtask(
    parent_task_id: Annotated[int, Path(gt=0)],
    subtask_data: SubtaskCreate,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await create_subtask_service(
        database=database,
        parent_task_id=parent_task_id,
        current_user=current_user,
        subtask_data=subtask_data,
    )