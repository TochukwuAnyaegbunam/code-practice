from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.user import User
from todo_api.schemas.invitations import (
    InvitationResponse,
    InvitationTokenRequest,
)

from .decline_invitation import decline_invitation
from .decode_invitation_token import decode_invitation_token


async def decline_invitation_from_token(
    database: AsyncSession,
    current_user: User,
    invitation_data: InvitationTokenRequest,
) -> InvitationResponse:
    invitation_id, version = decode_invitation_token(
        invitation_data.token
    )

    return await decline_invitation(
        database=database,
        invitation_id=invitation_id,
        current_user=current_user,
        version=version,
    )