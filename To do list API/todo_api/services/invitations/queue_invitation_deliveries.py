from datetime import datetime, timezone

from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.invitation_delivery import InvitationDelivery
from todo_api.services.invitations.exceptions import (
    InvitationConflictError,
    InvitationExpiredError,
)


async def queue_invitation_deliveries(
    database: AsyncSession,
    invitation: Invitation,
    *,
    include_email: bool=True
) -> None:
    if invitation.id is None or invitation.version is None:
        raise InvitationConflictError(
            "Save the invitation before queuing delivery."
        )

    if invitation.status != InvitationStatus.PENDING.value:
        raise InvitationConflictError(
            "This invitation is no longer pending."
        )

    now = int(datetime.now(timezone.utc).timestamp())

    if invitation.expires_at <= now:
        raise InvitationExpiredError()

    channels = []

    if include_email:
        channels.append("email")

    if invitation.recipient_id is not None:
        channels.append("in_app")

    for channel in channels:
        statement = (
            insert(InvitationDelivery)
            .values(
                invitation_id=invitation.id,
                invitation_version=invitation.version,
                channel=channel,
                status="pending",
                attempts=0,
                available_at=now,
                created_at=now,
            )
            .on_conflict_do_nothing(
                index_elements=[
                    "invitation_id",
                    "invitation_version",
                    "channel",
                ],
            )
        )

        await database.execute(statement)