from datetime import datetime, timezone

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.user import User

from .cancel_invitation_deliveries import cancel_invitation_deliveries
from .exceptions import InvitationConflictError, InvitationExpiredError
from .permissions import (
    invitation_actor_filter,
    invitation_recipient_filter,
)


async def close_recipient_invitation(
    database: AsyncSession,
    invitation: Invitation,
    current_user: User,
    *,
    new_status: InvitationStatus,
) -> None:
    if new_status not in {
        InvitationStatus.ACCEPTED,
        InvitationStatus.DECLINED,
    }:
        raise ValueError(
            "Recipient responses must be accepted or declined."
        )

    now = int(datetime.now(timezone.utc).timestamp())

    if invitation.expires_at <= now:
        raise InvitationExpiredError()

    result = await database.execute(
        update(Invitation).where(
            Invitation.id == invitation.id,
            Invitation.version == invitation.version,
            Invitation.status == InvitationStatus.PENDING.value,
            Invitation.expires_at > now,
            invitation_recipient_filter(current_user),
            invitation_actor_filter(current_user),
        ).values(
            status=new_status.value,
            recipient_id=current_user.id,
            closed_at=now,
            version=Invitation.version + 1,
        ),
        execution_options={"synchronize_session": False},
    )

    if result.rowcount != 1:
        raise InvitationConflictError()

    await cancel_invitation_deliveries(
        database,
        [invitation.id],
    )