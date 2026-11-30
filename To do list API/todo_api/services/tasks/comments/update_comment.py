from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.comment_mention import CommentMention
from todo_api.models.task_comment import TaskComment
from todo_api.models.user import User
from todo_api.schemas.tasks.comments import CommentResponse, CommentUpdate
from todo_api.services.transactions import commit_changes
from todo_api.services.notifications.purge_comment_notifications import purge_comment_notifications
from todo_api.services.notifications.queue_comment_mentions import queue_comment_mentions

from .exceptions import (
    CommentConflictError,
    CommentNotFoundError,
    CommentPermissionError,
)
from .get_comment import get_comment
from .lock_comment_task import lock_comment_task
from .validate_mentions import validate_mentions

async def update_comment(
    database: AsyncSession,
    task_id: int,
    comment_id: int,
    current_user: User,
    comment_data: CommentUpdate,
) -> CommentResponse:
    try:
        await lock_comment_task(database, task_id, current_user)

        comment = await database.scalar(
            select(TaskComment).where(
                TaskComment.id == comment_id,
                TaskComment.task_id == task_id,
            ).execution_options(populate_existing=True)
        )

        if comment is None:
            raise CommentNotFoundError()

        if comment.author_id != current_user.id:
            raise CommentPermissionError()

        if comment.version != comment_data.version:
            raise CommentConflictError()

        mentioned_ids = await validate_mentions(
            database,
            task_id,
            comment_data.mentioned_user_ids,
        )

        existing_mentions = set(
            (
                await database.scalars(
                    select(CommentMention.user_id).where(
                        CommentMention.comment_id == comment_id,
                    )
                )
            ).all()
        )

        changed = (
            comment.body != comment_data.body
            or existing_mentions != set(mentioned_ids)
        )

        if changed:
            result = await database.execute(
                update(TaskComment).where(
                    TaskComment.id == comment_id,
                    TaskComment.task_id == task_id,
                    TaskComment.author_id == current_user.id,
                    TaskComment.version == comment_data.version,
                ).values(
                    body=comment_data.body,
                    version=TaskComment.version + 1,
                ),
                execution_options={"synchronize_session": False},
            )

            if result.rowcount != 1:
                raise CommentConflictError()

            await database.execute(
                delete(CommentMention).where(
                    CommentMention.comment_id == comment_id,
                ),
                execution_options={"synchronize_session": False},
            )

            if mentioned_ids:
                await database.execute(
                    insert(CommentMention),
                    [
                        {"comment_id": comment_id, "user_id": user_id}
                        for user_id in mentioned_ids
                    ],
                )

            await purge_comment_notifications(
                database,
                [comment_id],
                recipient_ids=existing_mentions - set(mentioned_ids),
            )

            await queue_comment_mentions(
                database,
                task_id=task_id,
                comment_id=comment_id,
                comment_version=comment_data.version + 1,
                actor_id=current_user.id,
                recipient_ids=set(mentioned_ids) - existing_mentions,
            )

        response = await get_comment(
            database,
            task_id,
            comment_id,
            current_user,
        )

        await commit_changes(database)
        return response

    except Exception:
        await database.rollback()
        raise