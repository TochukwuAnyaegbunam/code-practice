from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.user import User
from todo_api.schemas.invitations import InvitationResponse
from todo_api.services.transactions import commit_changes

from .close_recipient_invitation import close_recipient_invitation
from .lock_pending_invitation import lock_pending_invitation


async def decline_invitation(
    database: AsyncSession,
    invitation_id: str,
    current_user: User,
    *,
    version: int,
) -> InvitationResponse:
    try:
        invitation = await lock_pending_invitation(
            database,
            invitation_id,
            current_user,
            version=version,
        )

        await close_recipient_invitation(
            database,
            invitation,
            current_user,
            new_status=InvitationStatus.DECLINED,
        )

        await database.refresh(invitation)

        response = InvitationResponse.model_validate(invitation)

        await commit_changes(database)
        return response

    except BaseException:
        await database.rollback()
        raise