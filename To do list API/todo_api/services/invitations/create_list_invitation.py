from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.user import User
from todo_api.schemas.invitations import (
    InvitationResponse,
    ListInvitationCreate,
)

from .create_invitation import create_invitation


async def create_list_invitation(
    database: AsyncSession,
    list_id: int,
    current_user: User,
    invitation_data: ListInvitationCreate,
) -> InvitationResponse:
    return await create_invitation(
        database=database,
        current_user=current_user,
        recipient_email=str(invitation_data.email),
        list_id=list_id,
        list_role=invitation_data.list_role,
    )