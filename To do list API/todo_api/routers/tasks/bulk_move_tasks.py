from fastapi import APIRouter

from todo_api.schemas.tasks.bulk import (
    BulkMoveResponse,
    BulkMoveTasks,
)
from todo_api.services.tasks.bulk.bulk_move_tasks import (
    bulk_move_tasks as bulk_move_tasks_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.patch(
    "/bulk/move",
    response_model=BulkMoveResponse,
)
async def bulk_move_tasks(
    task_data: BulkMoveTasks,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await bulk_move_tasks_service(
        database=database,
        current_user=current_user,
        task_data=task_data,
    )