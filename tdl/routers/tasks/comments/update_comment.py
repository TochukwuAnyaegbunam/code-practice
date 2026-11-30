from typing import Annotated
from fastapi import APIRouter, Path

from tdl.schemas.tasks.comments import CommentResponse, CommentUpdate
from tdl.services.tasks.comments.update_comment import (
    update_comment as update_comment_service,
)

from ..dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.put("/{comment_id}", response_model=CommentResponse)
async def update_task_comment(
    task_id: Annotated[int, Path(gt=0)],
    comment_id: Annotated[int, Path(gt=0)],
    comment_data: CommentUpdate,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await update_comment_service(
        database=database,
        task_id=task_id,
        comment_id=comment_id,
        current_user=current_user,
        comment_data=comment_data,
    )