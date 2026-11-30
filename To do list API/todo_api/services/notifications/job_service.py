from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import and_, or_, select, update

from todo_api.database import async_session_factory
from todo_api.models.notification_delivery import NotificationDelivery

MAX_ATTEMPTS = 5
LEASE_SECONDS = 600

def current_timestamp() -> int:
    return int(datetime.now(timezone.utc).timestamp())

def owned_job_filter(job_id: str, lock_token: str):
    return and_(
        NotificationDelivery.id == job_id,
        NotificationDelivery.status == "processing",
        NotificationDelivery.lock_token == lock_token,
        NotificationDelivery.locked_until > current_timestamp(),
    )

def _ready_job_filter(now: int):
    return or_(
        and_(
            NotificationDelivery.status == "pending",
            NotificationDelivery.available_at <= now,
        ),
        and_(
            NotificationDelivery.status == "processing",
            NotificationDelivery.locked_until <= now,
        ),
    )

async def claim_delivery() -> tuple[str, str] | None:
    now = current_timestamp()
    lock_token = uuid4().hex

    async with async_session_factory() as database:
        await database.execute(
            update(NotificationDelivery).where(
                _ready_job_filter(now),
                NotificationDelivery.attempts >= MAX_ATTEMPTS,
            ).values(
                status="failed",
                lock_token=None,
                locked_until=None,
                last_error="Maximum delivery attempts reached",
            ),
            execution_options={"synchronize_session": False},
        )

        candidate = (
            select(NotificationDelivery.id).where(
                _ready_job_filter(now),
                NotificationDelivery.attempts < MAX_ATTEMPTS,
            ).order_by(
                NotificationDelivery.available_at,
                NotificationDelivery.id,
            ).limit(1).scalar_subquery()
        )

        statement = (
            update(NotificationDelivery).where(
                NotificationDelivery.id == candidate,
                _ready_job_filter(now),
                NotificationDelivery.attempts < MAX_ATTEMPTS,
            ).values(
                status="processing",
                lock_token=lock_token,
                locked_until=now + LEASE_SECONDS,
                attempts=NotificationDelivery.attempts + 1,
            ).returning(NotificationDelivery.id)
        )

        job_id = await database.scalar(
            statement,
            execution_options={"synchronize_session": False},
        )

        await database.commit()

    if job_id is None:
        return None

    return job_id, lock_token

async def complete_delivery(job_id: str, lock_token: str) -> bool:
    async with async_session_factory() as database:
        result = await database.execute(update(NotificationDelivery)
            .where(owned_job_filter(job_id, lock_token)).values(
                status="completed",
                completed_at=current_timestamp(),
                lock_token=None,
                locked_until=None,
                last_error=None,
            ),
            execution_options={"synchronize_session": False},
        )

        await database.commit()
        return result.rowcount == 1

async def retry_delivery(
    job_id: str,
    lock_token: str,
    error: Exception,
) -> None:
    async with async_session_factory() as database:
        attempts = await database.scalar(
            select(NotificationDelivery.attempts).where(
                owned_job_filter(job_id, lock_token)
            )
        )

        if attempts is None:
            return

        exhausted = attempts >= MAX_ATTEMPTS
        delay = min(60 * 2 ** (attempts - 1), 3600)

        await database.execute(update(NotificationDelivery)
            .where(owned_job_filter(job_id, lock_token)).values(
                status="failed" if exhausted else "pending",
                available_at=current_timestamp() + delay,
                lock_token=None,
                locked_until=None,
                last_error=type(error).__name__,
            ),
            execution_options={"synchronize_session": False},
        )

        await database.commit()