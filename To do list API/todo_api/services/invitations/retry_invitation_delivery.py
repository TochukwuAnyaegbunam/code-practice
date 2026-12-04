from datetime import datetime, timezone

from sqlalchemy import update

from todo_api.config import settings
from todo_api.database import async_session_factory
from todo_api.models.invitation_delivery import InvitationDelivery


async def retry_invitation_delivery(
    job_id: str,
    lock_token: str,
    error: Exception,
) -> None:
    now = int(datetime.now(timezone.utc).timestamp())

    async with async_session_factory() as database:
        attempts = await database.scalar(
            update(InvitationDelivery).where(
                InvitationDelivery.id == job_id,
                InvitationDelivery.status == "processing",
                InvitationDelivery.lock_token == lock_token,
            ).values(
                attempts=InvitationDelivery.attempts,
            ).returning(
                InvitationDelivery.attempts,
            ).execution_options(synchronize_session=False)
        )

        if attempts is None:
            return

        failed = attempts >= settings.invitation_delivery_max_attempts

        delay = (
            0
            if failed
            else min(5 * (2 ** max(attempts - 1, 0)), 300)
        )

        await database.execute(
            update(InvitationDelivery).where(
                InvitationDelivery.id == job_id,
                InvitationDelivery.status == "processing",
                InvitationDelivery.lock_token == lock_token,
            ).values(
                status="failed" if failed else "pending",
                available_at=now + delay,
                lock_token=None,
                locked_until=None,
                completed_at=now if failed else None,
                last_error=type(error).__name__,
            ),
            execution_options={"synchronize_session": False},
        )

        await database.commit()