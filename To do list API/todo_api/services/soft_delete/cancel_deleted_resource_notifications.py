from sqlalchemy import or_, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.services.notifications.mention_events import COMMENT_MENTION_EVENT


async def cancel_deleted_resource_notifications(
    database: AsyncSession,
    *,
    cancelled_at: int,
    reason: str,
    task_ids: Select | None = None,
    comment_ids: Select | None = None,
) -> None:
    scopes = []

    if task_ids is not None:
        scopes.append(
            NotificationDelivery.data["task_id"].as_integer().in_(task_ids)
        )

    if comment_ids is not None:
        scopes.append(
            (
                NotificationDelivery.event_type == COMMENT_MENTION_EVENT
            ) & NotificationDelivery.data["comment_id"].as_integer().in_(comment_ids)
        )

    if not scopes:
        raise ValueError("A task or comment scope is required")

    await database.execute(
        update(NotificationDelivery)
        .where(
            or_(*scopes),
            NotificationDelivery.status.in_(("pending", "processing")),
        )
        .values(
            status="cancelled",
            completed_at=cancelled_at,
            lock_token=None,
            locked_until=None,
            last_error=reason,
        ),
        execution_options={"synchronize_session": False},
    )
