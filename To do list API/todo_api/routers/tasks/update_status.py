from fastapi import APIRouter
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.schemas.tasks.task_status_update import TaskStatusUpdate
from todo_api.services.tasks.task_service.update_status import update_status as update_status_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.patch("/{task_id}/status",response_model=TaskResponse)
async def update_task_status(
    task_id: int,
    task_data: TaskStatusUpdate,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await update_status_service(
        database=database,
        task_id=task_id,
        current_user=current_user,
        task_data=task_data,
    )
