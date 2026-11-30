from typing import Annotated
from fastapi import APIRouter, Path, Query

from todo_api.schemas.tasks.comments import CommentListResponse
from todo_api.services.tasks.comments.list_comments import (
    list_comments as list_comments_service,
)

from ..dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.get("", response_model=CommentListResponse)
async def list_task_comments(
    task_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await list_comments_service(
        database=database,
        task_id=task_id,
        current_user=current_user,
        limit=limit,
        offset=offset,
    )