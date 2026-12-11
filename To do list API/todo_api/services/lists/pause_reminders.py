from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.task import Tasks
from todo_api.services.soft_delete.task_is_live import task_is_live
from todo_api.services.notifications.reminder_service import REMINDER_EVENTS

async def pause_list_reminders(
    database: AsyncSession,
    list_id: int,
) -> None:
    task_ids = select(Tasks.id).where(
        Tasks.list_id == list_id,
    )

    await database.execute(
        update(Tasks).where(
            Tasks.list_id == list_id,
            task_is_live(),
        ).values(
            schedule_version=Tasks.schedule_version + 1,
            updated_at=Tasks.updated_at,
        ),
        execution_options={"synchronize_session": False},
    )

    await database.execute(update(NotificationDelivery).where(
            NotificationDelivery.event_type.in_(REMINDER_EVENTS),
            NotificationDelivery.status.in_(("pending", "processing")),
            NotificationDelivery.data["task_id"]
            .as_integer()
            .in_(task_ids),
        ).values(
            status="cancelled",
            lock_token=None,
            locked_until=None,
            last_error="List was archived",
        ),
        execution_options={"synchronize_session": False},
    )
