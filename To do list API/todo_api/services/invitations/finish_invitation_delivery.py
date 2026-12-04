from datetime import datetime, timezone
from typing import Literal

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.invitation_delivery import InvitationDelivery


async def finish_invitation_delivery(
    database: AsyncSession,
    job_id: str,
    lock_token: str,
    *,
    status: Literal["completed", "cancelled"],
    reason: str | None = None,
) -> bool:
    now = int(datetime.now(timezone.utc).timestamp())

    result = await database.execute(
        update(InvitationDelivery).where(
            InvitationDelivery.id == job_id,
            InvitationDelivery.status == "processing",
            InvitationDelivery.lock_token == lock_token,
        ).values(
            status=status,
            lock_token=None,
            locked_until=None,
            completed_at=now,
            last_error=reason,
        ),
        execution_options={"synchronize_session": False},
    )

    return result.rowcount == 1