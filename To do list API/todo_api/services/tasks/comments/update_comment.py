from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.comment_mention import CommentMention
from todo_api.models.task_comment import TaskComment
from todo_api.models.user import User
from todo_api.schemas.tasks.comments import CommentResponse, CommentUpdate
from todo_api.services.activity import record_activity
from todo_api.services.soft_delete.comment_is_live import comment_is_live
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
        task = await lock_comment_task(database, task_id, current_user)

        comment = await database.scalar(
            select(TaskComment).where(
                TaskComment.id == comment_id,
                TaskComment.task_id == task_id,
                comment_is_live(),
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

        body_changed = comment.body != comment_data.body
        changed = (
            body_changed
            or existing_mentions != set(mentioned_ids)
        )

        if changed:
            result = await database.execute(
                update(TaskComment).where(
                    TaskComment.id == comment_id,
                    TaskComment.task_id == task_id,
                    TaskComment.author_id == current_user.id,
                    TaskComment.version == comment_data.version,
                    comment_is_live(),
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

            changed_fields = []

            if body_changed:
                changed_fields.append("body")

            if existing_mentions != set(mentioned_ids):
                changed_fields.append("mentioned_user_ids")

            await record_activity(
                database,
                action="task.comment_updated",
                actor_id=current_user.id,
                list_id=task.list_id,
                task_id=task_id,
                data={
                    "comment_id": comment_id,
                    "version": comment_data.version + 1,
                    "changed_fields": changed_fields,
                    "mentions_added": sorted(
                        set(mentioned_ids) - existing_mentions
                    ),
                    "mentions_removed": sorted(
                        existing_mentions - set(mentioned_ids)
                    ),
                },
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
