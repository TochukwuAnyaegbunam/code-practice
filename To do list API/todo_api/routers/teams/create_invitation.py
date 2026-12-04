from typing import Annotated

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import get_current_user
from todo_api.database import get_async_database
from todo_api.models.user import User
from todo_api.schemas.invitations import (
    InvitationResponse,
    TeamInvitationCreate,
)
from todo_api.services.invitations.create_team_invitation import (
    create_team_invitation as create_team_invitation_service,
)


router = APIRouter()


@router.post(
    "/{team_id}/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_team_invitation(
    team_id: Annotated[int, Path(gt=0)],
    invitation_data: TeamInvitationCreate,
    database: Annotated[
        AsyncSession,
        Depends(get_async_database),
    ],
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
):
    return await create_team_invitation_service(
        database=database,
        team_id=team_id,
        current_user=current_user,
        invitation_data=invitation_data,
    )