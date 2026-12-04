from datetime import datetime, timezone
from sqlite3 import SQLITE_CONSTRAINT_UNIQUE

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.config import settings
from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.user import User
from todo_api.schemas.invitations import InvitationResponse
from todo_api.services.transactions import commit_changes

from .cancel_invitation_deliveries import cancel_invitation_deliveries
from .exceptions import (
    InvitationConflictError,
    InvitationRecipientNotEligibleError,
)
from .lock_invitation_actor import lock_invitation_actor
from .permissions import (
    get_managed_invitation,
    invitation_actor_filter,
    invitation_management_filter,
)
from .queue_invitation_deliveries import queue_invitation_deliveries
from .validate_invitation_recipient import validate_invitation_recipient


async def resend_invitation(
    database: AsyncSession,
    invitation_id: str,
    current_user: User,
    *,
    version: int,
) -> InvitationResponse:
    try:
        await lock_invitation_actor(database, current_user)

        invitation = await get_managed_invitation(
            database,
            invitation_id,
            current_user,
        )

        if invitation.version != version:
            raise InvitationConflictError()

        allowed_statuses = [
            InvitationStatus.PENDING.value,
            InvitationStatus.EXPIRED.value,
        ]

        if invitation.status not in allowed_statuses:
            raise InvitationConflictError(
                "Only pending or expired invitations can be resent."
            )

        recipient = await validate_invitation_recipient(
            database,
            current_user,
            invitation.recipient_email,
            team_id=invitation.team_id,
            list_id=invitation.list_id,
        )

        if invitation.recipient_id is not None and (
            recipient is None
            or recipient.id != invitation.recipient_id
        ):
            raise InvitationRecipientNotEligibleError(
                "The recipient account no longer matches this invitation."
            )

        now = int(datetime.now(timezone.utc).timestamp())

        result = await database.execute(
            update(Invitation).where(
                Invitation.id == invitation_id,
                Invitation.version == version,
                Invitation.status.in_(allowed_statuses),
                invitation_management_filter(current_user),
                invitation_actor_filter(current_user),
            ).values(
                recipient_id=(
                    recipient.id
                    if recipient is not None
                    else None
                ),
                invited_by_id=current_user.id,
                status=InvitationStatus.PENDING.value,
                expires_at=now + settings.invitation_expire_hours * 3600,
                closed_at=None,
                version=Invitation.version + 1,
            ),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise InvitationConflictError()

        await cancel_invitation_deliveries(
            database,
            [invitation_id],
        )

        await database.refresh(invitation)

        await queue_invitation_deliveries(
            database,
            invitation,
        )

        response = InvitationResponse.model_validate(invitation)

        await commit_changes(database)
        return response

    except IntegrityError as error:
        await database.rollback()

        if (
            getattr(error.orig, "sqlite_errorcode", None)
            == SQLITE_CONSTRAINT_UNIQUE
        ):
            raise InvitationConflictError(
                "Another pending invitation already exists "
                "for this email and destination."
            ) from error

        raise

    except BaseException:
        await database.rollback()
        raise