from datetime import datetime, timezone

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation

from .cancel_invitation_deliveries import cancel_invitation_deliveries


async def expire_invitations(
    database: AsyncSession,
    scope: ColumnElement[bool],
) -> None:
    now = int(datetime.now(timezone.utc).timestamp())

    result = await database.scalars(
        update(Invitation).where(
            scope,
            Invitation.status == InvitationStatus.PENDING.value,
            Invitation.expires_at <= now,
        ).values(
            status=InvitationStatus.EXPIRED.value,
            closed_at=now,
            version=Invitation.version + 1,
        ).returning(
            Invitation.id,
        ),
        execution_options={"synchronize_session": False},
    )

    await cancel_invitation_deliveries(
        database,
        list(result.all()),
    )