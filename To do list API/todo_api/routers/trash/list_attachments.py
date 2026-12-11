from typing import Annotated

from fastapi import APIRouter, Query

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.schemas.trash import TrashPage, TrashQuery
from todo_api.services.trash.list_trash import list_trash

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.get("/attachments", response_model=TrashPage)
async def list_deleted_attachments(
    query: Annotated[TrashQuery, Query()],
    database: DatabaseSession,
    current_user: CurrentUser,
) -> TrashPage:
    return await list_trash(
        database, TrashResourceType.ATTACHMENT, current_user, query,
    )
