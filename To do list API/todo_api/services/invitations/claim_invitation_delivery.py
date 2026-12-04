from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import and_, or_, select, update

from todo_api.config import settings
from todo_api.database import async_session_factory
from todo_api.models.invitation_delivery import InvitationDelivery


async def claim_invitation_delivery() -> tuple[str, str] | None:
    now = int(datetime.now(timezone.utc).timestamp())
    lock_token = uuid4().hex

    ready = or_(
        and_(
            InvitationDelivery.status == "pending",
            InvitationDelivery.available_at <= now,
        ),
        and_(
            InvitationDelivery.status == "processing",
            InvitationDelivery.locked_until <= now,
        ),
    )

    async with async_session_factory() as database:
        await database.execute(
            update(InvitationDelivery).where(
                ready,
                InvitationDelivery.attempts
                >= settings.invitation_delivery_max_attempts,
            ).values(
                status="failed",
                lock_token=None,
                locked_until=None,
                completed_at=now,
                last_error="Maximum delivery attempts reached.",
            ),
            execution_options={"synchronize_session": False},
        )

        next_job = (
            select(InvitationDelivery.id)
            .where(
                ready,
                InvitationDelivery.attempts
                < settings.invitation_delivery_max_attempts,
            )
            .order_by(
                InvitationDelivery.available_at,
                InvitationDelivery.created_at,
                InvitationDelivery.id,
            )
            .limit(1)
            .correlate(None)
            .scalar_subquery()
        )

        statement = (
            update(InvitationDelivery)
            .where(
                InvitationDelivery.id == next_job,
                ready,
                InvitationDelivery.attempts
                < settings.invitation_delivery_max_attempts,
            )
            .values(
                status="processing",
                attempts=InvitationDelivery.attempts + 1,
                lock_token=lock_token,
                locked_until=(
                    now + settings.invitation_delivery_lease_seconds
                ),
                completed_at=None,
            )
            .returning(InvitationDelivery.id)
            .execution_options(synchronize_session=False)
        )

        job_id = await database.scalar(statement)
        await database.commit()

    if job_id is None:
        return None

    return job_id, lock_token