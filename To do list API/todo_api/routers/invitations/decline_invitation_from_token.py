from fastapi import APIRouter

from todo_api.schemas.invitations import (
    InvitationResponse,
    InvitationTokenRequest,
)
from todo_api.services.invitations.decline_invitation_from_token import (
    decline_invitation_from_token as decline_invitation_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.post(
    "/decline",
    response_model=InvitationResponse,
)
async def decline_invitation_from_token(
    invitation_data: InvitationTokenRequest,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await decline_invitation_service(
        database=database,
        current_user=current_user,
        invitation_data=invitation_data,
    )