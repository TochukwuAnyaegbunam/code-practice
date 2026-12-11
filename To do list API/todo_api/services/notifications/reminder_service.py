from datetime import datetime, timezone
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.services.soft_delete.list_is_live import list_is_live
from todo_api.services.soft_delete.task_is_live import task_is_live
from todo_api.services.notifications.event_keys import build_event_key
from todo_api.enums.task_status import TaskStatus


REMINDER_EVENTS = (
    "task_due",
    "task_overdue",
    "task_reminder",
)

async def cancel_task_reminders(
    database: AsyncSession,
    task_id: int,
) -> None:
    statement = (
        update(NotificationDelivery).where(
            NotificationDelivery.data["task_id"].as_integer() == task_id,
            NotificationDelivery.event_type.in_(REMINDER_EVENTS),
            NotificationDelivery.status.in_(("pending", "processing")),
        ).values(
            status="cancelled",
            lock_token=None,
            locked_until=None,
        )
    )

    await database.execute(
        statement,
        execution_options={"synchronize_session": False},
    )

async def sync_task_reminders(
    database: AsyncSession,
    task: Tasks,
) -> None:
    await cancel_task_reminders(database, task.id)

    live_id = await database.scalar(
        select(Tasks.id).where(Tasks.id == task.id, task_is_live())
    )

    if live_id is None:
        return

    if task.Status==TaskStatus.RESOLVED.value:
        return

    if task.list_id is not None:
        task_list = await database.scalar(
            select(TaskList)
            .where(TaskList.id == task.list_id, list_is_live())
            .execution_options(populate_existing=True)
        )

        if task_list is None or task_list.archived_at is not None:
            return

    now = int(datetime.now(timezone.utc).timestamp())

    reminders = []

    if task.due_at is not None:
        reminders.extend(
            [
                (
                    "task_due",
                    task.due_at - task.due_reminder_minutes * 60,
                    "Task due soon",
                    f'Your task "{task.Name}" is due soon.',
                ),
                (
                    "task_overdue",
                    task.due_at + task.overdue_reminder_minutes * 60,
                    "Task overdue",
                    f'Your task "{task.Name}" is overdue.',
                ),
            ]
        )

    if task.reminder_at is not None:
        reminders.append(
            (
                "task_reminder",
                task.reminder_at,
                "Task reminder",
                f'Remember to finish "{task.Name}".',
            )
        )

    for event_type, scheduled_for, title, message in reminders:
        if scheduled_for <= now:
            continue

        event_key = build_event_key(
            task_id=task.id,
            event_type=event_type,
            event_id=f"schedule-{task.schedule_version}",
            recipient_id=task.user_id,
        )

        for channel in ("email", "in_app"):
            database.add(
                NotificationDelivery(
                    user_id=task.user_id,
                    event_key=event_key,
                    event_type=event_type,
                    channel=channel,
                    title=title,
                    message=message,
                    data={
                        "task_id": task.id,
                        "schedule_version": task.schedule_version,
                    },
                    scheduled_for=scheduled_for,
                    available_at=scheduled_for,
                )
            )
