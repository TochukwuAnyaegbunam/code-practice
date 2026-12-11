from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks


async def position_restored_tasks(
    database: AsyncSession,
    tasks: list[Any],
) -> None:
    groups = {}
    for task in tasks:
        if task.list_id is not None:
            groups.setdefault((task.list_id, task.parent_task_id), []).append(task)

    for (list_id, parent_id), siblings in groups.items():
        parent_scope = (
            Tasks.parent_task_id.is_(None)
            if parent_id is None else Tasks.parent_task_id == parent_id
        )
        maximum = await database.scalar(
            select(func.max(Tasks.position)).where(
                Tasks.list_id == list_id,
                parent_scope,
                Tasks.deleted_at.is_(None),
            )
        )
        position = (maximum if maximum is not None else -1) + 1
        for task in sorted(siblings, key=lambda item: (item.position, item.id)):
            task.position = position
            position += 1
