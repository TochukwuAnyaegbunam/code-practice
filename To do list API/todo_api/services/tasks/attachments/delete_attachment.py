from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.user import User
from todo_api.services.lists.permissions import get_active_list
from todo_api.services.soft_delete.get_soft_delete_values import get_soft_delete_values
from todo_api.services.soft_delete.record_soft_deletion import record_soft_deletion
from todo_api.services.tasks.list_helpers import task_list_filter
from todo_api.services.tasks.permissions import get_visible_task
from todo_api.services.transactions import commit_changes

from .attachment_deletion_filter import attachment_deletion_filter
from .exceptions import (
    AttachmentConflictError,
    AttachmentNotFoundError,
    AttachmentPermissionError,
)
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

        values = get_soft_delete_values(current_user.id)
        changed_id = await database.scalar(
            update(TaskAttachment)
            .where(
                TaskAttachment.id == attachment_id,
                TaskAttachment.task_id == task_id,
                TaskAttachment.deleted_at.is_(None),
                TaskAttachment.id.in_(guarded),
            )
            .values(**values)
            .returning(TaskAttachment.id),
            execution_options={"synchronize_session": False},
        )

        if changed_id is None:
            raise AttachmentConflictError()

        await database.refresh(task)

        await record_soft_deletion(
            database,
            target_type="attachment",
            target_id=attachment_id,
            actor_id=current_user.id,
            values=values,
            reason="attachment_deleted",
            list_id=task.list_id,
            team_id=task.team_id,
            task_id=task_id,
            data={"attachment_id": attachment_id},
        )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
