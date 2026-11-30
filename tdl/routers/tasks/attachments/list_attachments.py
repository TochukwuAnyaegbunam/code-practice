from typing import Annotated

from fastapi import APIRouter, Path

from tdl.schemas.tasks.attachments import AttachmentListResponse
from tdl.services.tasks.attachments.list_attachments import (
    list_attachments as list_attachments_service,
)

from ..dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.get("/{task_id}/attachments", response_model=AttachmentListResponse)
async def list_task_attachments(
    task_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await list_attachments_service(
        database=database,
        task_id=task_id,
        current_user=current_user,
    )
