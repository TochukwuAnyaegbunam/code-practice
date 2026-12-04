from typing import Annotated

from fastapi import APIRouter, Path

from todo_api.schemas.invitations import (
    InvitationResponse,
    InvitationVersionRequest,
)
from todo_api.services.invitations.resend_invitation import (
    resend_invitation as resend_invitation_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.post(
    "/{invitation_id}/resend",
    response_model=InvitationResponse,
)
async def resend_invitation(
    invitation_id: Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")],
    invitation_data: InvitationVersionRequest,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await resend_invitation_service(
        database=database,
        invitation_id=invitation_id,
        current_user=current_user,
        version=invitation_data.version,
    )