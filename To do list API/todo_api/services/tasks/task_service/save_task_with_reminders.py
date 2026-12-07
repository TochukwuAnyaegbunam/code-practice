from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.task_status import TaskStatus
from todo_api.models.task import Tasks
from todo_api.services.notifications.reminder_service import (
    sync_task_reminders,
)
from todo_api.services.notifications.task_event_service import (
    queue_task_change_notifications,
)
from todo_api.services.tasks.history.record_task_status_change import (
    record_task_status_change,
)
from todo_api.services.transactions import commit_changes
from todo_api.services.activity import record_task_activity_change


async def save_task_with_reminders(
    database: AsyncSession,
    task: Tasks,
    actor_id: int,
    before: dict[str, object],
) -> None:
    try:
        await database.refresh(task)

        await record_task_status_change(
            database,
            task,
            actor_id,
            previous_status=TaskStatus(before["Status"]).value,
        )

        await record_task_activity_change(
            database,
            task,
            actor_id,
            before,
            action=(
                "task.status_changed"
                if before["Status"] != task.Status
                else "task.updated"
            )
        )

        await sync_task_reminders(database, task)

        await queue_task_change_notifications(
            database,
            task,
            actor_id,
            before,
        )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise