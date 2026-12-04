from fastapi import APIRouter

from todo_api.schemas.invitations import (
    InvitationResponse,
    InvitationTokenRequest,
)
from todo_api.services.invitations.accept_invitation_from_token import (
    accept_invitation_from_token as accept_invitation_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.post(
    "/accept",
    response_model=InvitationResponse,
)
async def accept_invitation_from_token(
    invitation_data: InvitationTokenRequest,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await accept_invitation_service(
        database=database,
        current_user=current_user,
        invitation_data=invitation_data,
    )