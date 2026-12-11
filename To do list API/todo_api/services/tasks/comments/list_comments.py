from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.task_comment import TaskComment
from todo_api.models.user import User
from todo_api.schemas.tasks.comments import CommentListResponse
from todo_api.services.soft_delete.comment_is_live import comment_is_live
from todo_api.services.tasks.permissions import (
    get_visible_task,
    task_visibility_filter,
)

from .read_comment_responses import read_comment_responses

async def list_comments(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    *,
    limit: int = 20,
    offset: int = 0,
) -> CommentListResponse:
    await get_visible_task(database, task_id, current_user)

    total = await database.scalar(
        select(func.count(TaskComment.id))
        .select_from(TaskComment)
        .join(Tasks, Tasks.id == TaskComment.task_id).where(
            Tasks.id == task_id,
            task_visibility_filter(current_user),
            comment_is_live(),
        )
    )

    items = await read_comment_responses(
        database,
        task_id,
        current_user,
        limit=limit,
        offset=offset,
    )

    return CommentListResponse(
        items=items,
        total=total or 0,
        limit=limit,
        offset=offset,
    )
