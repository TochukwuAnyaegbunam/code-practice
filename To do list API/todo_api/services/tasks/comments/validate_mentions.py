from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.services.tasks.permissions import task_visibility_filter

from .exceptions import CommentMentionError

async def validate_mentions(
    database: AsyncSession,
    task_id: int,
    user_ids: list[int],
) -> list[int]:
    mentioned_ids = list(dict.fromkeys(user_ids))

    if not mentioned_ids:
        return []

    result = await database.scalars(
        select(User).where(
            User.id.in_(mentioned_ids),
            User.is_active.is_(True),
            User.email_verified.is_(True),
        ).execution_options(populate_existing=True)
    )

    users = result.all()

    if len(users) != len(mentioned_ids):
        raise CommentMentionError()

    for user in users:
        visible_task_id = await database.scalar(
            select(Tasks.id).where(
                Tasks.id == task_id,
                task_visibility_filter(user),
            )
        )

        if visible_task_id is None:
            raise CommentMentionError()

    return mentioned_ids