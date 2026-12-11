from asyncio import to_thread

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.constants.attachments import MAX_TASK_ATTACHMENTS
from todo_api.models.task_attachment import TaskAttachment
from todo_api.services.tasks.attachments.attachment_path import attachment_path

from .exceptions import TrashConflictError


async def validate_restored_attachments(
    database: AsyncSession,
    attachments: list[TaskAttachment],
) -> None:
    task_ids = {attachment.task_id for attachment in attachments}
    if not task_ids:
        return

    counts = await database.execute(
        select(TaskAttachment.task_id, func.count(TaskAttachment.id))
        .where(
            TaskAttachment.task_id.in_(task_ids),
            TaskAttachment.deleted_at.is_(None),
        )
        .group_by(TaskAttachment.task_id)
    )
    if any(count > MAX_TASK_ATTACHMENTS for _, count in counts.all()):
        raise TrashConflictError(
            "Restoration would exceed the 10-attachment limit. "
            "Remove an active attachment and retry."
        )

    for attachment in attachments:
        try:
            present = await to_thread(attachment_path(attachment.storage_key).is_file)
        except (OSError, ValueError) as error:
            raise TrashConflictError("A retained attachment file is unavailable.") from error
        if not present:
            raise TrashConflictError("A retained attachment file is unavailable.")
