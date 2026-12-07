from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks

from .record_activity import record_activity
from .snapshot_task_activity import snapshot_task_activity


async def record_task_activity_change(
    database: AsyncSession,
    task: Tasks,
    actor_id: int,
    before: dict[str, object],
    *,
    action: str = "task.updated",
) -> None:
    after = snapshot_task_activity(task)

    changed_fields = [
        field
        for field, value in after.items()
        if before[field] != value
    ]

    if not changed_fields:
        return

    
    value_fields = [
        field
        for field in changed_fields
        if field != "Description"
    ]

    await record_activity(
        database,
        action=action,
        actor_id=actor_id,
        list_id=task.list_id,
        task_id=task.id,
        data={
            "changed_fields": changed_fields,
            "before": {
                field: before[field]
                for field in value_fields
            },
            "after": {
                field: after[field]
                for field in value_fields
            },
        },
    )

    previous_list_id = before["list_id"]

    if (
        previous_list_id is not None
        and previous_list_id != task.list_id
    ):
        await record_activity(
            database,
            action="task.moved_out",
            actor_id=actor_id,
            list_id=previous_list_id,
            data={
                "task_id": task.id,
            },
        )