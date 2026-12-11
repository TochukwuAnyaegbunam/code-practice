from datetime import datetime, timezone
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.constants.attachments import MAX_TASK_ATTACHMENTS
from todo_api.models.attachment_cleanup import AttachmentCleanup
from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.user import User
from todo_api.schemas.tasks.attachments import AttachmentResponse
from todo_api.services.activity import record_activity
from todo_api.services.soft_delete.attachment_is_live import attachment_is_live
from todo_api.services.tasks.list_helpers import require_task_list_editable
from todo_api.services.tasks.permissions import (
    get_visible_task,
    require_task_manager,
)
from todo_api.services.transactions import commit_changes

from .exceptions import (
    AttachmentConflictError,
    AttachmentLimitError,
    AttachmentStorageError,
)
from .lock_attachment_task import lock_attachment_task
from .read_attachment_upload import read_attachment_upload
from .run_file_operation import run_file_operation
from .write_attachment_file import write_attachment_file


UPLOAD_CLEANUP_DELAY_SECONDS = 3600

async def upload_attachment(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    upload: UploadFile,
) -> AttachmentResponse:
    try:
        task = await get_visible_task(database, task_id, current_user)
        await require_task_manager(database, task_id, current_user)
        await require_task_list_editable(database, task, current_user)

        count_query = select(func.count(TaskAttachment.id)).where(
            TaskAttachment.task_id == task_id,
            attachment_is_live(),
        )

        count = await database.scalar(count_query)

        if count >= MAX_TASK_ATTACHMENTS:
            raise AttachmentLimitError()

        filename, content_type, content = await read_attachment_upload(
            upload
        )

        storage_key = uuid4().hex
        now = int(datetime.now(timezone.utc).timestamp())

        database.add(
            AttachmentCleanup(
                storage_key=storage_key,
                available_at=now + UPLOAD_CLEANUP_DELAY_SECONDS,
            )
        )

        await commit_changes(database)

        claimed = await database.execute(
            update(AttachmentCleanup).where(AttachmentCleanup.storage_key == storage_key)
            .values(available_at=AttachmentCleanup.available_at),
            execution_options={"synchronize_session": False},
        )

        if claimed.rowcount != 1:
            raise AttachmentConflictError()

        await lock_attachment_task(database, task_id, current_user)

        count = await database.scalar(count_query)

        if count >= MAX_TASK_ATTACHMENTS:
            raise AttachmentLimitError()

        await run_file_operation(
            write_attachment_file,
            storage_key,
            content,
        )

        attachment = TaskAttachment(
            task_id=task_id,
            uploader_id=current_user.id,
            storage_key=storage_key,
            original_filename=filename,
            content_type=content_type,
            size_bytes=len(content),
        )

        database.add(attachment)
        await database.flush()

        response = AttachmentResponse.model_validate(attachment)

        await record_activity(
            database,
            action="task.attachment_uploaded",
            actor_id=current_user.id,
            list_id=task.list_id,
            task_id=task_id,
            data={
                "attachment_id": attachment.id,
                "content_type": attachment.content_type,
                "size_bytes": attachment.size_bytes,
            },
        )

        await database.execute(
            delete(AttachmentCleanup).where(
                AttachmentCleanup.storage_key == storage_key,
            ),
            execution_options={"synchronize_session": False},
        )

        await commit_changes(database)
        return response

    except OSError as error:
        await database.rollback()
        raise AttachmentStorageError() from error

    except BaseException:
        await database.rollback()
        raise

    finally:
        await upload.close()
