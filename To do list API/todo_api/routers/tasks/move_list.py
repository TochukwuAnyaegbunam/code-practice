from fastapi import APIRouter

from todo_api.schemas.tasks.task_move_list import TaskMoveList
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.services.tasks.move_list import move_task_to_list

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.put("/{task_id}/list", response_model=TaskResponse)
async def move_task_list(
    task_id: int,
    move_data: TaskMoveList,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await move_task_to_list(
        database=database,
        task_id=task_id,
        current_user=current_user,
        move_data=move_data,
    )
