from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.services.notifications.reminder_service import sync_task_reminders
from todo_api.services.notifications.task_event_service import queue_task_change_notifications
from todo_api.services.transactions import commit_changes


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
