from typing import Annotated

from fastapi import APIRouter, Path, Response, status

from todo_api.services.tasks.attachments.delete_attachment import (
    delete_attachment as delete_attachment_service,
)

from ..dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.delete(
    "/{task_id}/attachments/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_task_attachment(
    task_id: Annotated[int, Path(gt=0)],
    attachment_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    await delete_attachment_service(
        database=database,
        task_id=task_id,
        attachment_id=attachment_id,
        current_user=current_user,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
