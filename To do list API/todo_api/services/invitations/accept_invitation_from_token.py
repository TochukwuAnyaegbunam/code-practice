from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.user import User
from todo_api.schemas.invitations import (
    InvitationResponse,
    InvitationTokenRequest,
)

from .accept_invitation import accept_invitation
from .decode_invitation_token import decode_invitation_token


async def accept_invitation_from_token(
    database: AsyncSession,
    current_user: User,
    invitation_data: InvitationTokenRequest,
) -> InvitationResponse:
    invitation_id, version = decode_invitation_token(
        invitation_data.token
    )

    return await accept_invitation(
        database=database,
        invitation_id=invitation_id,
        current_user=current_user,
        version=version,
    )