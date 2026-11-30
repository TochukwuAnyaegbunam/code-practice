from typing import Annotated

from fastapi import APIRouter, Query
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.services.tasks.task_service.list_tasks import list_tasks as list_tasks_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.get("/", response_model=list[TaskResponse])
async def list_tasks(
    database: DatabaseSession,
    current_user: CurrentUser,
    list_id: Annotated[int | None, Query(gt=0)] = None,
    include_archived: bool = False,
):
    return await list_tasks_service(
        database=database,
        current_user=current_user,
        list_id=list_id,
        include_archived=include_archived,
    )
