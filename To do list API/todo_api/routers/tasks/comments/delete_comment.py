from typing import Annotated
from fastapi import APIRouter, Path, Response, status

from todo_api.services.tasks.comments.delete_comment import (
    delete_comment as delete_comment_service,
)

from ..dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.delete(
    "/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_task_comment(
    task_id: Annotated[int, Path(gt=0)],
    comment_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    await delete_comment_service(
        database=database,
        task_id=task_id,
        comment_id=comment_id,
        current_user=current_user,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)