from typing import Annotated
from fastapi import APIRouter, Path, Response, status

from todo_api.routers.tasks.dependencies import CurrentUser, DatabaseSession
from todo_api.services.tasks.labels.remove_label import (
    remove_label as remove_label_service,
)

router = APIRouter()

@router.delete(
    "/{task_id}/labels/{label_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
async def remove_label(
    task_id: Annotated[int, Path(gt=0)],
    label_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
) -> Response:
    await remove_label_service(
        database=database,
        task_id=task_id,
        label_id=label_id,
        current_user=current_user,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)