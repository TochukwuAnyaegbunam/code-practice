from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.services.tasks.exceptions import TaskNotFoundError
from todo_api.services.tasks.permissions import task_visibility_filter
from todo_api.services.tasks.subtasks.lock_task_family import lock_task_family

from .reject_bulk_overlap import reject_bulk_overlap

async def lock_bulk_selection(
    database: AsyncSession,
    task_ids: list[int],
    current_user: User,
    *,
    allow_assignee: bool = False,
) -> dict[int, list[Tasks]]:
    result = await database.scalars(
        select(Tasks).where(
            Tasks.id.in_(task_ids),
            task_visibility_filter(current_user),
        ).execution_options(populate_existing=True)
    )

    selected_tasks = list(result.all())

    if len(selected_tasks) != len(task_ids):
        raise TaskNotFoundError()

    reject_bulk_overlap(selected_tasks)

    families: dict[int, list[Tasks]] = {}

    for task_id in sorted(task_ids):
        families[task_id] = await lock_task_family(
            database,
            task_id,
            current_user,
            allow_assignee=allow_assignee,
        )

    locked_tasks = [
        families[task_id][0]
        for task_id in task_ids
    ]

    reject_bulk_overlap(locked_tasks)

    return {
        task_id: families[task_id]
        for task_id in task_ids
    }