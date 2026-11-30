from fastapi import APIRouter
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.schemas.tasks.task_update import TaskUpdate
from todo_api.services.tasks.task_service.update_task import update_task as update_task_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await update_task_service(
        database=database,
        task_id=task_id,
        current_user=current_user,
        task_data=task_data,
    )
