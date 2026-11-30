from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Path, Response

from todo_api.services.tasks.attachments.download_attachment import (
    download_attachment as download_attachment_service,
)

from ..dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.get(
    "/{task_id}/attachments/{attachment_id}/download",
    response_class=Response,
    responses={
        200: {
            "description": "Download the attachment",
            "content": {
                "application/octet-stream": {
                    "schema": {"type": "string", "format": "binary"},
                },
            },
        },
    },
)
async def download_task_attachment(
    task_id: Annotated[int, Path(gt=0)],
    attachment_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    filename, content_type, content = await download_attachment_service(
        database=database,
        task_id=task_id,
        attachment_id=attachment_id,
        current_user=current_user,
    )

    return Response(
        content=content,
        headers={
            "Content-Type": content_type,
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename, safe='')}",
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
