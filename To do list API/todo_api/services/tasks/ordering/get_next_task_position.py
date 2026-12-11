from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.services.soft_delete.task_is_live import task_is_live

async def get_next_task_position(
    database: AsyncSession,
    list_id: int | None,
    parent_task_id: int | None = None,
) -> int:
    if list_id is None:
        return 0

    parent_filter = (
        Tasks.parent_task_id.is_(None)
        if parent_task_id is None
        else Tasks.parent_task_id == parent_task_id
    )

    maximum = await database.scalar(
        select(func.max(Tasks.position)).where(
            Tasks.list_id == list_id,
            parent_filter,
            task_is_live(),
        )
    )

    return (maximum if maximum is not None else -1) + 1
