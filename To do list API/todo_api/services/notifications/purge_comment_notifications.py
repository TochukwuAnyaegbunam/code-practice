from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.notifications import Notification

from .mention_events import COMMENT_MENTION_EVENT

async def purge_comment_notifications(
    database: AsyncSession,
    comment_ids: Select | list[int],
    *,
    recipient_ids: set[int] | None = None,
) -> None:
    if recipient_ids is not None and not recipient_ids:
        return

    for model in (NotificationDelivery, Notification):
        statement = delete(model).where(
            model.event_type == COMMENT_MENTION_EVENT,
            model.data["comment_id"].as_integer().in_(comment_ids),
        )

        if recipient_ids is not None:
            statement = statement.where(
                model.user_id.in_(recipient_ids),
            )

        await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )