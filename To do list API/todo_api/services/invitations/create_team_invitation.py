from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.user import User
from todo_api.schemas.invitations import (
    InvitationResponse,
    TeamInvitationCreate,
)

from .create_invitation import create_invitation


async def create_team_invitation(
    database: AsyncSession,
    team_id: int,
    current_user: User,
    invitation_data: TeamInvitationCreate,
) -> InvitationResponse:
    return await create_invitation(
        database=database,
        current_user=current_user,
        recipient_email=str(invitation_data.email),
        team_id=team_id,
    )