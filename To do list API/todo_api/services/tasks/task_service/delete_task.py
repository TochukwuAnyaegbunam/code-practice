from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.services.soft_delete.get_soft_delete_values import get_soft_delete_values
from todo_api.services.soft_delete.soft_delete_tasks import soft_delete_tasks
from todo_api.services.tasks.subtasks.lock_task_family import lock_task_family
from todo_api.services.transactions import commit_changes


async def delete_task(
    database: AsyncSession,
    task_id: int,
    current_user: User,
) -> None:
    try:
        family = await lock_task_family(database, task_id, current_user)
        task = family[0]

        scope = Tasks.id == task_id

        if task.parent_task_id is None:
            scope = or_(scope, Tasks.parent_task_id == task_id)

        values = get_soft_delete_values(current_user.id)

        await soft_delete_tasks(
            database,
            task_ids=select(Tasks.id).where(scope),
            values=values,
            actor_id=current_user.id,
            reason="task_deleted",
        )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
