from typing import Annotated

from fastapi import APIRouter, Path

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.schemas.trash import RestoreResponse
from todo_api.services.trash.restore_resource import restore_resource

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.post("/comments/{comment_id}/restore", response_model=RestoreResponse)
async def restore_deleted_comment(
    comment_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
) -> RestoreResponse:
    return await restore_resource(
        database,
        TrashResourceType.COMMENT,
        comment_id,
        current_user,
    )
