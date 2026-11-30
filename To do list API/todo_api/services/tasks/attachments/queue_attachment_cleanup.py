from datetime import datetime, timezone
from sqlalchemy import func
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from todo_api.models.attachment_cleanup import AttachmentCleanup

async def queue_attachment_cleanup(
    database: AsyncSession,
    storage_keys: Select,
) -> None:
    keys = set((await database.scalars(storage_keys)).all())

    if not keys:
        return

    now = int(datetime.now(timezone.utc).timestamp())

    await database.execute(
        insert(AttachmentCleanup).on_conflict_do_update(
            index_elements=["storage_key"],
            set_={
                "available_at": func.min(
                    AttachmentCleanup.available_at,
                    now,
                ),
            },
        ),
        [
            {
                "storage_key": key,
                "available_at": now,
                "attempts": 0,
            }
            for key in keys
        ],
    )