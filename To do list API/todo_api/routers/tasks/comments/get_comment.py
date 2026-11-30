from typing import Annotated
from fastapi import APIRouter, Path

from todo_api.schemas.tasks.comments import CommentResponse
from todo_api.services.tasks.comments.get_comment import (
    get_comment as get_comment_service,
)

from ..dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.get("/{comment_id}", response_model=CommentResponse)
async def get_task_comment(
    task_id: Annotated[int, Path(gt=0)],
    comment_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await get_comment_service(
        database=database,
        task_id=task_id,
        comment_id=comment_id,
        current_user=current_user,
    )