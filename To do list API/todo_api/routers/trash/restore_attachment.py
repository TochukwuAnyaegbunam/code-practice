from typing import Annotated

from fastapi import APIRouter, Path

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.schemas.trash import RestoreResponse
from todo_api.services.trash.restore_resource import restore_resource

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.post("/attachments/{attachment_id}/restore", response_model=RestoreResponse)
async def restore_deleted_attachment(
    attachment_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
) -> RestoreResponse:
    return await restore_resource(
        database,
        TrashResourceType.ATTACHMENT,
        attachment_id,
        current_user,
    )
