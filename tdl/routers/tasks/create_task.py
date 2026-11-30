from fastapi import APIRouter, status
from tdl.schemas.tasks.task_creation import TaskCreate
from tdl.schemas.tasks.task_response import TaskResponse
from tdl.services.tasks.task_service.create_task import create_task as create_task_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.post(
    "/",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_task(
    task_data: TaskCreate,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await create_task_service(
        database=database,
        current_user=current_user,
        task_data=task_data,
    )
