import logging
from datetime import datetime, timezone
from sqlalchemy import delete, select, update

from todo_api.database import async_session_factory
from todo_api.models.avatar_cleanup import AvatarCleanup
from todo_api.services.users.avatar_service import purge_stored_avatar


logger = logging.getLogger(__name__)


async def process_avatar_cleanup() -> bool:
    now = int(datetime.now(timezone.utc).timestamp())

    async with async_session_factory() as database:
        result = await database.execute(
            select(
                AvatarCleanup.avatar_key,
                AvatarCleanup.attempts,
            ).where(AvatarCleanup.available_at <= now).order_by(
                AvatarCleanup.available_at,
                AvatarCleanup.avatar_key,
            ).limit(1)
        )

        job = result.first()

        if job is None:
            return False

        avatar_key, attempts = job

    try:
        await purge_stored_avatar(avatar_key)

    except (OSError, ValueError) as error:
        logger.exception("Avatar cleanup failed")

        delay = min(60 * 2 ** min(attempts, 6), 3600)
        retry_at = (
            int(datetime.now(timezone.utc).timestamp()) + delay
        )

        async with async_session_factory() as database:
            await database.execute(update(AvatarCleanup)
            .where(AvatarCleanup.avatar_key == avatar_key).values(
                    attempts=AvatarCleanup.attempts + 1,
                    available_at=retry_at,
                    last_error=type(error).__name__,
                )
            )
            await database.commit()

        return True

    async with async_session_factory() as database:
        await database.execute(
            delete(AvatarCleanup).where(
                AvatarCleanup.avatar_key == avatar_key,
            )
        )
        await database.commit()

    return True