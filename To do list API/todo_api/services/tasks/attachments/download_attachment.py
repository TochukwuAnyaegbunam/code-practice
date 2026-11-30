from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.user import User

from .exceptions import AttachmentNotFoundError, AttachmentStorageError
from .read_attachment_file import read_attachment_file
from .run_file_operation import run_file_operation
from .visible_attachment_query import visible_attachment_query


async def download_attachment(
    database: AsyncSession,
    task_id: int,
    attachment_id: int,
    current_user: User,
) -> tuple[str, str, bytes]:
    query = visible_attachment_query(task_id, current_user).where(
        TaskAttachment.id == attachment_id,
    )
    attachment = await database.scalar(query)

    if attachment is None:
        raise AttachmentNotFoundError()

    storage_key = attachment.storage_key
    filename = attachment.original_filename
    content_type = attachment.content_type
    expected_size = attachment.size_bytes

    try:
        content = await run_file_operation(
            read_attachment_file,
            storage_key,
            expected_size,
        )
    except FileNotFoundError as error:
        raise AttachmentNotFoundError() from error
    except (OSError, ValueError) as error:
        raise AttachmentStorageError() from error

    # File I/O can yield to a deletion or access change; check again before replying.
    still_visible = await database.scalar(
        query.with_only_columns(TaskAttachment.id).where(
            TaskAttachment.storage_key == storage_key,
        )
    )

    if still_visible is None:
        raise AttachmentNotFoundError()

    return filename, content_type, content
