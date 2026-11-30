from typing import Annotated

from fastapi import APIRouter, File, Path, UploadFile, status

from todo_api.schemas.tasks.attachments import AttachmentResponse
from todo_api.services.tasks.attachments.upload_attachment import (
    upload_attachment as upload_attachment_service,
)

from ..dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.post(
    "/{task_id}/attachments",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_task_attachment(
    task_id: Annotated[int, Path(gt=0)],
    file: Annotated[
        UploadFile,
        File(description="Task attachment, maximum 10 MB"),
    ],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await upload_attachment_service(
        database=database,
        task_id=task_id,
        current_user=current_user,
        upload=file,
    )