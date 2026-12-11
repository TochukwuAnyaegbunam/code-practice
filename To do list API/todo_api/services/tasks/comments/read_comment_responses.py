from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.comment_mention import CommentMention
from todo_api.models.task import Tasks
from todo_api.models.task_comment import TaskComment
from todo_api.models.user import User
from todo_api.schemas.tasks.comments import CommentResponse
from todo_api.services.tasks.permissions import task_visibility_filter
from todo_api.services.soft_delete.comment_is_live import comment_is_live

from .exceptions import CommentNotFoundError

async def read_comment_responses(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    *,
    comment_id: int | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[CommentResponse]:
    statement = (
        select(
            TaskComment.id,
            TaskComment.task_id,
            TaskComment.author_id,
            User.username.label("author_username"),
            TaskComment.body,
            TaskComment.version,
            TaskComment.created_at,
            TaskComment.updated_at,
        )
        .select_from(TaskComment).join(Tasks, Tasks.id == TaskComment.task_id)
        .join(User, User.id == TaskComment.author_id).where(
            Tasks.id == task_id,
            task_visibility_filter(current_user),
            comment_is_live(),
        ).order_by(TaskComment.created_at, TaskComment.id)
        .limit(limit).offset(offset)
    )

    if comment_id is not None:
        statement = statement.where(TaskComment.id == comment_id)

    result = await database.execute(statement)
    rows = result.mappings().all()

    if not rows:
        if comment_id is not None:
            raise CommentNotFoundError()

        return []

    comment_ids = [row["id"] for row in rows]
    mentions_by_comment = {
        comment_id: [] for comment_id in comment_ids
    }

    mention_result = await database.execute(
        select(
            CommentMention.comment_id,
            CommentMention.user_id,
            User.username,
        )
        .select_from(CommentMention).join(User, User.id == CommentMention.user_id)
        .where(CommentMention.comment_id.in_(comment_ids))
        .order_by(CommentMention.comment_id, CommentMention.user_id)
    )

    for mention in mention_result.mappings():
        mentions_by_comment[mention["comment_id"]].append(
            {
                "user_id": mention["user_id"],
                "username": mention["username"],
            }
        )

    return [
        CommentResponse(
            **dict(row),
            mentions=mentions_by_comment[row["id"]],
        )
        for row in rows
    ]
