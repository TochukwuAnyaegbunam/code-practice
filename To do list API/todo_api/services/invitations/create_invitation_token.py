from datetime import datetime, timezone

import jwt

from todo_api.config import settings
from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.services.invitations.exceptions import (
    InvitationConflictError,
    InvitationExpiredError,
)


def create_invitation_token(invitation: Invitation) -> str:
    if invitation.id is None or invitation.version is None:
        raise InvitationConflictError(
            "Save the invitation before creating its token."
        )

    if invitation.status != InvitationStatus.PENDING.value:
        raise InvitationConflictError(
            "This invitation is no longer pending."
        )

    now = int(datetime.now(timezone.utc).timestamp())

    if invitation.expires_at <= now:
        raise InvitationExpiredError()

    payload = {
        "sub": invitation.id,
        "aud": "invitation",
        "purpose": "invitation",
        "invitation_version": invitation.version,
        "exp": invitation.expires_at,
    }

    return jwt.encode(
        payload,
        settings.key,
        algorithm="HS256",
    )