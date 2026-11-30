from typing import Annotated
from fastapi import APIRouter, Path, status

from todo_api.schemas.tasks.comments import CommentCreation, CommentResponse
from todo_api.services.tasks.comments.create_comment import (
    create_comment as create_comment_service,
)

from ..dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.post(
    "",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_task_comment(
    task_id: Annotated[int, Path(gt=0)],
    comment_data: CommentCreation,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await create_comment_service(
        database=database,
        task_id=task_id,
        current_user=current_user,
        comment_data=comment_data,
    )