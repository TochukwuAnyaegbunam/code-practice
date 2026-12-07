from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.comment_mention import CommentMention
from todo_api.models.task_comment import TaskComment
from todo_api.models.user import User
from todo_api.schemas.tasks.comments import CommentCreation, CommentResponse
from todo_api.services.activity import record_activity
from todo_api.services.transactions import commit_changes
from todo_api.services.notifications.queue_comment_mentions import (
    queue_comment_mentions,
)

from .get_comment import get_comment
from .lock_comment_task import lock_comment_task
from .validate_mentions import validate_mentions

async def create_comment(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    comment_data: CommentCreation,
) -> CommentResponse:
    try:
        task = await lock_comment_task(database, task_id, current_user)

        mentioned_ids = await validate_mentions(
            database,
            task_id,
            comment_data.mentioned_user_ids,
        )

        comment = TaskComment(
            task_id=task_id,
            author_id=current_user.id,
            body=comment_data.body,
        )

        database.add(comment)
        await database.flush()

        if mentioned_ids:
            await database.execute(
                insert(CommentMention),
                [
                    {"comment_id": comment.id, "user_id": user_id}
                    for user_id in mentioned_ids
                ],
            )

        await queue_comment_mentions(
            database,
            task_id=task_id,
            comment_id=comment.id,
            comment_version=comment.version,
            actor_id=current_user.id,
            recipient_ids=set(mentioned_ids),
        )

        await record_activity(
            database,
            action="task.comment_created",
            actor_id=current_user.id,
            list_id=task.list_id,
            task_id=task_id,
            data={
                "comment_id": comment.id,
                "mentioned_user_ids": sorted(mentioned_ids),
            },
        )

        response = await get_comment(
            database,
            task_id,
            comment.id,
            current_user,
        )

        await commit_changes(database)
        return response

    except Exception:
        await database.rollback()
        raise
