from sqlalchemy.ext.asyncio import AsyncSession

from tdl.models.task import Tasks
from tdl.services.notifications.reminder_service import sync_task_reminders
from tdl.services.notifications.task_event_service import queue_task_change_notifications
from tdl.services.transactions import commit_changes


async def save_task_with_reminders(
    database: AsyncSession,
    task: Tasks,
    actor_id: int,
    before: dict[str, object],
) -> None:
    try:
        await database.refresh(task)
        await sync_task_reminders(database, task)
        await queue_task_change_notifications(database, task, actor_id, before)
        await commit_changes(database)
    except Exception:
        await database.rollback()
        raise
