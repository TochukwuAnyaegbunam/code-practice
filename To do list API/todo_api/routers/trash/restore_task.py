from typing import Annotated

from fastapi import APIRouter, Path

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.schemas.trash import RestoreResponse, RestoreOptions
from todo_api.services.trash.restore_resource import restore_resource

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.post("/tasks/{task_id}/restore", response_model=RestoreResponse)
async def restore_deleted_task(
    task_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
    options: RestoreOptions | None = None,
) -> RestoreResponse:
    return await restore_resource(
        database,
        TrashResourceType.TASK,
        task_id,
        current_user,
        fallback_assignee_id=(
            options.fallback_assignee_id if options is not None else None
        ),
    )
