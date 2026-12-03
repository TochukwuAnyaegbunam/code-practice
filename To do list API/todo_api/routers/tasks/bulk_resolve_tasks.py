from fastapi import APIRouter

from todo_api.schemas.tasks.bulk import (
    BulkResolveResponse,
    BulkResolveTasks,
)
from todo_api.services.tasks.bulk.bulk_resolve_tasks import (
    bulk_resolve_tasks as bulk_resolve_tasks_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.patch(
    "/bulk/resolve",
    response_model=BulkResolveResponse,
)
async def bulk_resolve_tasks(
    task_data: BulkResolveTasks,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await bulk_resolve_tasks_service(
        database=database,
        current_user=current_user,
        task_data=task_data,
    )