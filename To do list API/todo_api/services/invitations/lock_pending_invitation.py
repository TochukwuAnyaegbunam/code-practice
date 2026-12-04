from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.user import User

from .exceptions import (
    InvalidInvitationTokenError,
    InvitationConflictError,
    InvitationExpiredError,
)
from .lock_invitation_actor import lock_invitation_actor
from .permissions import get_recipient_invitation


async def lock_pending_invitation(
    database: AsyncSession,
    invitation_id: str,
    current_user: User,
    *,
    version: int,
) -> Invitation:
    await lock_invitation_actor(
        database,
        current_user,
    )

    invitation = await get_recipient_invitation(
        database,
        invitation_id,
        current_user,
    )

    now = int(datetime.now(timezone.utc).timestamp())

    if (
        invitation.status == InvitationStatus.EXPIRED.value
        or invitation.expires_at <= now
    ):
        raise InvitationExpiredError()

    if invitation.status != InvitationStatus.PENDING.value:
        raise InvitationConflictError(
            "This invitation has already been answered or revoked."
        )

    if invitation.version != version:
        raise InvalidInvitationTokenError()

    return invitation