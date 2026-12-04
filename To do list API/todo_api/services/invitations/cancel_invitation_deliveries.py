from collections.abc import Sequence
from datetime import datetime, timezone

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from todo_api.models.invitation_delivery import InvitationDelivery


async def cancel_invitation_deliveries(
    database: AsyncSession,
    invitation_ids: Sequence[str]|Select,
) -> None:
    if not isinstance(invitation_ids, Select) and not invitation_ids:
        return

    now = int(datetime.now(timezone.utc).timestamp())

    await database.execute(
        update(InvitationDelivery).where(
            InvitationDelivery.invitation_id.in_(invitation_ids),
            InvitationDelivery.status.in_(
                ["pending", "processing"]
            ),
        ).values(
            status="cancelled",
            lock_token=None,
            locked_until=None,
            completed_at=now,
        ),
        execution_options={"synchronize_session": False},
    )