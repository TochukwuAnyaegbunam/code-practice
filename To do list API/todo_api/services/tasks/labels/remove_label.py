from datetime import datetime, timezone
from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.task_label import TaskLabel
from todo_api.models.user import User
from todo_api.services.activity import record_activity
from todo_api.services.tasks.subtasks.lock_task_family import lock_task_family
from todo_api.services.transactions import commit_changes

async def remove_label(
    database: AsyncSession,
    task_id: int,
    label_id: int,
    current_user: User,
) -> None:
    try:
        family = await lock_task_family(
            database,
            task_id,
            current_user,
        )
        task = family[0]

        result = await database.execute(
            delete(TaskLabel).where(
                TaskLabel.task_id == task_id,
                TaskLabel.label_id == label_id,
            ),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount > 0:
            await database.execute(
                update(Tasks).where(
                    Tasks.id == task_id,
                ).values(
                    updated_at=int(
                        datetime.now(timezone.utc).timestamp()
                    ),
                ),
                execution_options={"synchronize_session": False},
            )

            await record_activity(
                database,
                action="task.label_removed",
                actor_id=current_user.id,
                list_id=task.list_id,
                task_id=task_id,
                data={"label_id": label_id},
            )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
