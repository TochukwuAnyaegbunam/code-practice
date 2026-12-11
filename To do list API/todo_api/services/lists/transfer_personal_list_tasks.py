from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.services.soft_delete.task_is_live import task_is_live
from todo_api.services.audit import record_audit
from todo_api.services.activity import (
    record_task_activity_change,
    snapshot_task_activity,
)
from todo_api.services.lists.exceptions import ListConflictError
from todo_api.services.notifications.reminder_service import sync_task_reminders
from todo_api.services.notifications.task_event_service import (
    queue_task_change_notifications,
)
from todo_api.services.tasks.labels.remove_out_of_scope_labels import (
    remove_out_of_scope_labels,
)

async def transfer_personal_list_tasks(
    database: AsyncSession,
    list_id: int,
    old_owner_id: int,
    new_owner_id: int,
    actor_id: int,
) -> None:
    result = await database.scalars(select(Tasks)
        .where(Tasks.list_id == list_id, task_is_live()).order_by(Tasks.id)
        .execution_options(populate_existing=True)
    )

    for task in result.all():
        if task.team_id is not None or task.owner_id != old_owner_id:
            raise ListConflictError(
                "The list contains a task whose ownership needs review."
            )

        before = snapshot_task_activity(task)

        statement = (
            update(Tasks).where(
                Tasks.id == task.id,
                Tasks.list_id == list_id,
                Tasks.team_id.is_(None),
                Tasks.owner_id == old_owner_id,
                Tasks.schedule_version == task.schedule_version,
                task_is_live(),
            ).values(
                owner_id=new_owner_id,
                schedule_version=Tasks.schedule_version + 1,
            )
        )

        changed = await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )

        if changed.rowcount != 1:
            raise ListConflictError()

        await database.refresh(task)

        await record_audit(
            database,
            action="task.ownership_transferred",
            target_type="task",
            target_id=task.id,
            actor_id=actor_id,
            list_id=list_id,
            team_id=task.team_id,
            data={
                "before": {"owner_id": old_owner_id},
                "after": {"owner_id": new_owner_id},
                "reason": "list_ownership_transferred",
            },
        )

        await record_task_activity_change(
            database,
            task,
            actor_id,
            before,
            action="task.ownership_transferred",
        )

        await remove_out_of_scope_labels(
            database,
            task,
        )

        await sync_task_reminders(database, task)
        
        await queue_task_change_notifications(
            database,
            task,
            actor_id,
            before,
        )
