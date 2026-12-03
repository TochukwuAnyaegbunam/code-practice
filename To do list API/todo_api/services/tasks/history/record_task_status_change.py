from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.task_status import TaskStatus
from todo_api.models.task import Tasks
from todo_api.models.task_status_history import TaskStatusHistory


async def record_task_status_change(
    database: AsyncSession,
    task: Tasks,
    actor_id: int | None,
    *,
    previous_status: str | None,
) -> None:
    new_status = TaskStatus(task.Status)

    old_status = (
        TaskStatus(previous_status)
        if previous_status is not None
        else None
    )

    if old_status == new_status:
        return

    database.add(
        TaskStatusHistory(
            task_id=task.id,
            list_id=task.list_id,
            changed_by_id=actor_id,
            from_status=(
                old_status.value
                if old_status is not None
                else None
            ),
            to_status=new_status.value,
            task_version=task.schedule_version,
        )
    )

    await database.flush()