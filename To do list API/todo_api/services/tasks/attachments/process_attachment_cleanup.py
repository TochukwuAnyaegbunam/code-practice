import logging
from datetime import datetime, timezone

from sqlalchemy import delete, select, update

from todo_api.database import async_session_factory
from todo_api.models.attachment_cleanup import AttachmentCleanup
from todo_api.models.task_attachment import TaskAttachment

from .remove_attachment_file import remove_attachment_file
from .run_file_operation import run_file_operation

logger = logging.getLogger(__name__)

async def process_attachment_cleanup() -> bool:
    now = int(datetime.now(timezone.utc).timestamp())

    async with async_session_factory() as database:
        candidate = (
            select(AttachmentCleanup.storage_key).where(AttachmentCleanup.available_at <= now)
            .order_by(
                AttachmentCleanup.available_at,
                AttachmentCleanup.storage_key,
            ).limit(1).scalar_subquery()
        )

        result = await database.execute(
            update(AttachmentCleanup).where(
                AttachmentCleanup.storage_key == candidate,
                AttachmentCleanup.available_at <= now,
            ).values(available_at=AttachmentCleanup.available_at)
            .returning(
                AttachmentCleanup.storage_key,
                AttachmentCleanup.attempts,
            ),
            execution_options={"synchronize_session": False},
        )

        job = result.one_or_none()

        if job is None:
            await database.rollback()
            return False

        storage_key, attempts = job

        referenced = await database.scalar(
            select(TaskAttachment.id).where(
                TaskAttachment.storage_key == storage_key,
            )
        )

        if referenced is None:
            try:
                await run_file_operation(
                    remove_attachment_file,
                    storage_key,
                )

            except (OSError, ValueError) as error:
                logger.exception("Attachment cleanup failed")

                delay = min(60 * 2 ** min(attempts, 6), 3600)

                await database.execute(
                    update(AttachmentCleanup).where(
                        AttachmentCleanup.storage_key == storage_key,
                    ).values(
                        attempts=AttachmentCleanup.attempts + 1,
                        available_at=now + delay,
                        last_error=type(error).__name__,
                    ),
                    execution_options={"synchronize_session": False},
                )

                await database.commit()
                return True

        await database.execute(
            delete(AttachmentCleanup).where(
                AttachmentCleanup.storage_key == storage_key,
            ),
            execution_options={"synchronize_session": False},
        )

        await database.commit()
        return True