from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.comment_mention import CommentMention
from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.task import Tasks
from todo_api.models.task_comment import TaskComment
from todo_api.models.user import User
from todo_api.services.soft_delete.comment_is_live import comment_is_live

async def mention_skip_reason(
    database: AsyncSession,
    job: NotificationDelivery,
    recipient: User,
    task: Tasks,
) -> str | None:
    comment_id = job.data.get("comment_id")
    version = job.data.get("comment_version")
    actor_id = job.data.get("actor_id")

    if (
        type(comment_id) is not int
        or type(version) is not int
        or version < 0
        or type(actor_id) is not int
    ):
        return "Invalid comment mention data"

    if actor_id == recipient.id:
        return "Self-mention notifications are disabled"

    comment = await database.scalar(
        select(TaskComment)
        .where(
            TaskComment.id == comment_id,
            TaskComment.task_id == task.id,
            TaskComment.author_id == actor_id,
            TaskComment.version >= version,
            comment_is_live(),
        )
        .execution_options(populate_existing=True)
    )

    if comment is None:
        return "Comment no longer exists or does not match this notification"

    mention = await database.get(
        CommentMention,
        (comment_id, recipient.id),
        populate_existing=True,
    )

    if mention is None:
        return "User is no longer mentioned in this comment"

    return None
