from datetime import datetime, timezone

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.user import User
from todo_api.schemas.invitations import InvitationResponse
from todo_api.services.transactions import commit_changes

from .cancel_invitation_deliveries import cancel_invitation_deliveries
from .exceptions import InvitationConflictError
from .lock_invitation_actor import lock_invitation_actor
from .permissions import (
    get_managed_invitation,
    invitation_actor_filter,
    invitation_management_filter,
)


async def revoke_invitation(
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

        allowed_statuses = [
            InvitationStatus.PENDING.value,
            InvitationStatus.EXPIRED.value,
        ]

        if (
            invitation.version != version
            or invitation.status not in allowed_statuses
        ):
            raise InvitationConflictError()

        now = int(datetime.now(timezone.utc).timestamp())

        result = await database.execute(
            update(Invitation).where(
                Invitation.id == invitation_id,
                Invitation.version == version,
                Invitation.status.in_(allowed_statuses),
                invitation_management_filter(current_user),
                invitation_actor_filter(current_user),
            ).values(
                status=InvitationStatus.REVOKED.value,
                closed_at=now,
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

        response = InvitationResponse.model_validate(invitation)

        await commit_changes(database)
        return response

    except BaseException:
        await database.rollback()
        raise