from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from todo_api.models.task import Tasks
from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.task_comment import TaskComment

from .cancel_deleted_resource_notifications import cancel_deleted_resource_notifications
from .record_soft_deletion import record_soft_deletion


async def soft_delete_tasks(
    database: AsyncSession,
    *,
    task_ids: Select,
    values: dict[str, Any],
    actor_id: int,
    reason: str,
) -> None:
    # The caller must first acquire its guarded resource write lock.
    await cancel_deleted_resource_notifications(
        database,
        task_ids=task_ids,
        cancelled_at=values["deleted_at"],
        reason=reason,
    )

    result = await database.execute(
        update(Tasks)
        .where(
            Tasks.id.in_(task_ids),
            Tasks.deleted_at.is_(None),
        )
        .values(
            **values,
            schedule_version=Tasks.schedule_version + 1,
            updated_at=values["deleted_at"],
        )
        .returning(
            Tasks.id,
            Tasks.list_id,
            Tasks.team_id,
            Tasks.parent_task_id,
        ),
        execution_options={"synchronize_session": False},
    )
    tasks = result.mappings().all()

    if not tasks:
        return

    tasks_by_id = {task["id"]: task for task in tasks}
    affected_tasks = select(Tasks.id).where(
        Tasks.deletion_batch_id == values["deletion_batch_id"],
        Tasks.id.in_(task_ids),
    )

    comments = await database.execute(
        update(TaskComment)
        .where(
            TaskComment.task_id.in_(affected_tasks),
            TaskComment.deleted_at.is_(None),
        )
        .values(
            **values,
            version=TaskComment.version + 1,
            updated_at=values["deleted_at"],
        )
        .returning(TaskComment.id, TaskComment.task_id),
        execution_options={"synchronize_session": False},
    )

    for comment_id, task_id in comments.all():
        task = tasks_by_id[task_id]
        await record_soft_deletion(
            database,
            target_type="comment",
            target_id=comment_id,
            actor_id=actor_id,
            values=values,
            reason=reason,
            list_id=task["list_id"],
            team_id=task["team_id"],
            task_id=task_id,
            data={"comment_id": comment_id},
        )

    attachments = await database.execute(
        update(TaskAttachment)
        .where(
            TaskAttachment.task_id.in_(affected_tasks),
            TaskAttachment.deleted_at.is_(None),
        )
        .values(**values)
        .returning(TaskAttachment.id, TaskAttachment.task_id),
        execution_options={"synchronize_session": False},
    )

    for attachment_id, task_id in attachments.all():
        task = tasks_by_id[task_id]
        await record_soft_deletion(
            database,
            target_type="attachment",
            target_id=attachment_id,
            actor_id=actor_id,
            values=values,
            reason=reason,
            list_id=task["list_id"],
            team_id=task["team_id"],
            task_id=task_id,
            data={"attachment_id": attachment_id},
        )

    for task in tasks:
        await record_soft_deletion(
            database,
            target_type="task",
            target_id=task["id"],
            actor_id=actor_id,
            values=values,
            reason=reason,
            list_id=task["list_id"],
            team_id=task["team_id"],
            task_id=task["id"],
            data={"parent_task_id": task["parent_task_id"]},
        )
