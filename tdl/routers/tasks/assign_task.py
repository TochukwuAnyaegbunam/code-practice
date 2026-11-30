from fastapi import APIRouter
from tdl.schemas.tasks.task_response import TaskResponse
from tdl.schemas.tasks.task_assignment import TaskAssignment
from tdl.services.tasks import assignment_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.put("/{task_id}/assignment",response_model=TaskResponse)
async def assign_task(
    task_id: int,
    assignment: TaskAssignment,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await assignment_service.assign_task(
        database=database,
        task_id=task_id,
        current_user=current_user,
        assignment=assignment,
    )
