from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.user import User
from todo_api.services.activity import record_activity
from todo_api.services.audit import record_audit
from todo_api.services.lists.permissions import get_active_list
from todo_api.services.tasks.list_helpers import task_list_filter
from todo_api.services.tasks.permissions import get_visible_task
from todo_api.services.transactions import commit_changes

from .attachment_deletion_filter import attachment_deletion_filter
from .exceptions import (
    AttachmentConflictError,
    AttachmentNotFoundError,
    AttachmentPermissionError,
)
from .queue_attachment_cleanup import queue_attachment_cleanup
from .visible_attachment_query import visible_attachment_query


async def delete_attachment(
    database: AsyncSession,
    task_id: int,
    attachment_id: int,
    current_user: User,
) -> None:
    try:
        task = await get_visible_task(database, task_id, current_user)
        query = visible_attachment_query(task_id, current_user).where(
            TaskAttachment.id == attachment_id,
        )

        if await database.scalar(query) is None:
            raise AttachmentNotFoundError()

        permitted = query.where(
            attachment_deletion_filter(current_user),
        ).with_only_columns(TaskAttachment.id)

        if await database.scalar(permitted) is None:
            raise AttachmentPermissionError()

        if task.list_id is not None:
            await get_active_list(database, task.list_id, current_user)

        guarded = permitted.where(
            task_list_filter(current_user, active_only=True),
        ).correlate(None)

        # Claim the row and SQLite write lock before reading its cleanup key.
        storage_key = await database.scalar(
            update(TaskAttachment)
            .where(
                TaskAttachment.id == attachment_id,
                TaskAttachment.task_id == task_id,
                TaskAttachment.id.in_(guarded),
            )
            .values(storage_key=TaskAttachment.storage_key)
            .returning(TaskAttachment.storage_key),
            execution_options={"synchronize_session": False},
        )

        if storage_key is None:
            raise AttachmentConflictError()

        await database.refresh(task)

        await queue_attachment_cleanup(
            database,
            select(TaskAttachment.storage_key).where(
                TaskAttachment.id == attachment_id,
                TaskAttachment.task_id == task_id,
            ),
        )

        result = await database.execute(
            delete(TaskAttachment).where(
                TaskAttachment.id == attachment_id,
                TaskAttachment.task_id == task_id,
                TaskAttachment.storage_key == storage_key,
            ),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise AttachmentConflictError()

        await record_activity(
            database,
            action="task.attachment_deleted",
            actor_id=current_user.id,
            list_id=task.list_id,
            task_id=task_id,
            data={"attachment_id": attachment_id},
        )

        await record_audit(
            database,
            action="task.attachment_deleted",
            target_type="attachment",
            target_id=attachment_id,
            actor_id=current_user.id,
            list_id=task.list_id,
            team_id=task.team_id,
            data={"task_id": task_id},
        )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
