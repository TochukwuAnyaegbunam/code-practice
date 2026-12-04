from typing import Annotated

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import get_current_user
from todo_api.database import get_async_database
from todo_api.models.user import User
from todo_api.schemas.invitations import (
    InvitationResponse,
    ListInvitationCreate,
)
from todo_api.services.invitations.create_list_invitation import (
    create_list_invitation as create_list_invitation_service,
)


router = APIRouter()


@router.post(
    "/{list_id}/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_list_invitation(
    list_id: Annotated[int, Path(gt=0)],
    invitation_data: ListInvitationCreate,
    database: Annotated[
        AsyncSession,
        Depends(get_async_database),
    ],
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
):
    return await create_list_invitation_service(
        database=database,
        list_id=list_id,
        current_user=current_user,
        invitation_data=invitation_data,
    )