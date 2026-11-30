from fastapi import APIRouter
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.services.tasks.task_service.get_task import get_task as get_task_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await get_task_service(
        database=database,
        task_id=task_id,
        current_user=current_user
    )
