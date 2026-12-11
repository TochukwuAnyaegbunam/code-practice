from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.schemas.tasks.task_reorder import TaskReorder
from todo_api.services.activity import record_activity
from todo_api.services.soft_delete.task_is_live import task_is_live
from todo_api.services.tasks.exceptions import (
    TaskAssignmentConflictError,
    TaskNotFoundError,
    TaskOrderError,
)
from todo_api.services.tasks.subtasks.lock_task_family import lock_task_family
from todo_api.services.transactions import commit_changes

async def reorder_task(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    order_data: TaskReorder,
) -> Tasks:
    try:
        family = await lock_task_family(
            database,
            task_id,
            current_user,
        )
        task = family[0]

        if task.list_id is None:
            raise TaskOrderError(
                "Add the task to a list before changing its order."
            )

        if order_data.before_task_id == task.id:
            raise TaskOrderError(
                "A task cannot be placed before itself."
            )

        sibling_filter = (
            Tasks.parent_task_id.is_(None)
            if task.parent_task_id is None
            else Tasks.parent_task_id == task.parent_task_id
        )

        result = await database.execute(
            select(
                Tasks.id,
                Tasks.position,
            ).where(
                Tasks.list_id == task.list_id,
                sibling_filter,
                task_is_live(),
            ).order_by(
                Tasks.position,
                Tasks.id,
            )
        )

        positions = {
            sibling_id: position
            for sibling_id, position in result.all()
        }

        if (
            order_data.before_task_id is not None
            and order_data.before_task_id not in positions
        ):
            raise TaskNotFoundError()

        original_ids = list(positions)
        ordered_ids = original_ids.copy()
        ordered_ids.remove(task.id)

        if order_data.before_task_id is None:
            ordered_ids.append(task.id)
        else:
            target_index = ordered_ids.index(
                order_data.before_task_id
            )
            ordered_ids.insert(target_index, task.id)

        if ordered_ids == original_ids:
            await commit_changes(database)
            return task

        for position, sibling_id in enumerate(ordered_ids):
            if positions[sibling_id] == position:
                continue

            changed = await database.execute(
                update(Tasks).where(
                    Tasks.id == sibling_id,
                    Tasks.list_id == task.list_id,
                    sibling_filter,
                    task_is_live(),
                ).values(
                    position=position,
                    updated_at=Tasks.updated_at,
                ),
                execution_options={"synchronize_session": False},
            )

            if changed.rowcount != 1:
                raise TaskAssignmentConflictError()

        await database.refresh(task)

        await record_activity(
            database,
            action="task.reordered",
            actor_id=current_user.id,
            list_id=task.list_id,
            task_id=task.id,
            data={
                "parent_task_id": task.parent_task_id,
                "previous_index": original_ids.index(task.id),
                "new_index": ordered_ids.index(task.id),
                "before_task_id": order_data.before_task_id,
            },
        )

        await commit_changes(database)

        return task

    except BaseException:
        await database.rollback()
        raise
