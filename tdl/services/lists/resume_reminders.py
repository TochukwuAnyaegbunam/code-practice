from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from tdl.models.task import Tasks
from tdl.services.notifications.reminder_service import sync_task_reminders
from tdl.enums.task_status import TaskStatus

async def resume_list_reminders(
    database: AsyncSession,
    list_id: int,
) -> None:
    result = await database.scalars(update(Tasks).where(
            Tasks.list_id == list_id,
            Tasks.Status !=TaskStatus.RESOLVED.value,
        ).values(
            schedule_version=Tasks.schedule_version + 1,
            updated_at=Tasks.updated_at,
        ).returning(Tasks),
        execution_options={"synchronize_session": False},
    )

    tasks = result.all()

    for task in tasks:
        await database.refresh(task)
        await sync_task_reminders(database, task)