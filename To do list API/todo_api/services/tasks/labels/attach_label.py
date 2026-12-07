from datetime import datetime, timezone
from sqlalchemy import update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.label import Label
from todo_api.models.task import Tasks
from todo_api.models.task_label import TaskLabel
from todo_api.models.user import User
from todo_api.services.activity import record_activity
from todo_api.services.labels.permissions import get_label_for_task
from todo_api.services.tasks.subtasks.lock_task_family import lock_task_family
from todo_api.services.transactions import commit_changes

async def attach_label(
    database: AsyncSession,
    task_id: int,
    label_id: int,
    current_user: User,
) -> Label:
    try:
        family = await lock_task_family(
            database,
            task_id,
            current_user,
        )
        task = family[0]

        label = await get_label_for_task(
            database,
            task_id,
            label_id,
            current_user,
        )

        statement = (
            insert(TaskLabel).values(
                task_id=task_id,
                label_id=label_id,
                added_by_id=current_user.id,
            ).on_conflict_do_nothing(
                index_elements=["task_id", "label_id"],
            ).returning(TaskLabel.task_id)
        )

        inserted_task_id = await database.scalar(statement)

        if inserted_task_id is not None:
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
                action="task.label_added",
                actor_id=current_user.id,
                list_id=task.list_id,
                task_id=task_id,
                data={"label_id": label_id},
            )

        await commit_changes(database)
        return label

    except BaseException:
        await database.rollback()
        raise
