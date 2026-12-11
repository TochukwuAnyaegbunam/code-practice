from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.task_comment import TaskComment
from todo_api.services.soft_delete.comment_is_live import comment_is_live
from todo_api.services.notifications.event_keys import build_event_key

from .mention_events import COMMENT_MENTION_EVENT

async def queue_comment_mentions(
    database: AsyncSession,
    *,
    task_id: int,
    comment_id: int,
    comment_version: int,
    actor_id: int,
    recipient_ids: set[int],
) -> None:
    live_comment = await database.scalar(
        select(TaskComment.id).where(
            TaskComment.id == comment_id,
            TaskComment.task_id == task_id,
            comment_is_live(),
        )
    )

    if live_comment is None:
        return

    now = int(datetime.now(timezone.utc).timestamp())
    rows = []

    for recipient_id in sorted(recipient_ids - {actor_id}):
        event_key = build_event_key(
            task_id=task_id,
            event_type=COMMENT_MENTION_EVENT,
            event_id=f"comment-{comment_id}-version-{comment_version}",
            recipient_id=recipient_id,
        )

        for channel in ("email", "in_app"):
            rows.append(
                {
                    "user_id": recipient_id,
                    "event_key": event_key,
                    "event_type": COMMENT_MENTION_EVENT,
                    "channel": channel,
                    "title": "You were mentioned",
                    "message": (
                        "You were mentioned in a comment "
                        f"on task #{task_id}."
                    ),
                    "data": {
                        "task_id": task_id,
                        "comment_id": comment_id,
                        "comment_version": comment_version,
                        "actor_id": actor_id,
                    },
                    "scheduled_for": now,
                    "available_at": now,
                }
            )

    if rows:
        await database.execute(
            insert(NotificationDelivery).on_conflict_do_nothing(
                index_elements=["event_key", "channel"],
            ),
            rows,
        )
