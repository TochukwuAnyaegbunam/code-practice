from typing import Annotated

from fastapi import APIRouter, Path

from todo_api.schemas.tasks.task_reorder import TaskReorder
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.services.tasks.ordering.reorder_task import (
    reorder_task as reorder_task_service,
)

from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.patch(
    "/{task_id}/order",
    response_model=TaskResponse,
)
async def reorder_task(
    task_id: Annotated[int, Path(gt=0)],
    order_data: TaskReorder,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await reorder_task_service(
        database=database,
        task_id=task_id,
        current_user=current_user,
        order_data=order_data,
    )