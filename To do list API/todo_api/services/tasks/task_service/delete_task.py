from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.notifications import Notification
from todo_api.models.task import Tasks
from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.user import User
from todo_api.services.activity import record_activity
from todo_api.services.audit.record_task_deletions import record_task_deletions
from todo_api.services.tasks.attachments.queue_attachment_cleanup import (
    queue_attachment_cleanup,
)
from todo_api.services.tasks.exceptions import TaskAssignmentConflictError
from todo_api.services.tasks.subtasks.lock_task_family import lock_task_family
from todo_api.services.transactions import commit_changes

async def delete_task(
    database: AsyncSession,
    task_id: int,
    current_user: User,
) -> None:
    try:
        family = await lock_task_family(
            database,
            task_id,
            current_user,
        )

        task_ids = [task.id for task in family]

        for model in (NotificationDelivery, Notification):
            await database.execute(
                delete(model).where(
                    model.data["task_id"].as_integer().in_(task_ids),
                ),
                execution_options={"synchronize_session": False},
            )

        await queue_attachment_cleanup(
            database,
            select(TaskAttachment.storage_key).where(
                TaskAttachment.task_id.in_(task_ids),
            ),
        )

        await record_task_deletions(
            database,
            task_ids=select(Tasks.id).where(Tasks.id.in_(task_ids)),
            actor_id=current_user.id,
            reason="task_deleted",
        )

        for member in family:
            await record_activity(
                database,
                action="task.deleted",
                actor_id=current_user.id,
                list_id=member.list_id,
                task_id=member.id,
                data={
                    "deleted_task_id": member.id,
                    "parent_task_id": member.parent_task_id,
                },
            )

        result = await database.execute(
            delete(Tasks).where(
                Tasks.id == task_id,
            ),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise TaskAssignmentConflictError()

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
