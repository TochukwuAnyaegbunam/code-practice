from typing import Annotated

from fastapi import APIRouter, Query

from todo_api.schemas.invitations import (
    InvitationListQuery,
    InvitationListResponse,
)
from todo_api.services.invitations.list_invitations import (
    list_invitations as list_invitations_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.get("/", response_model=InvitationListResponse)
async def list_my_invitations(
    filters: Annotated[InvitationListQuery, Query()],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await list_invitations_service(
        database=database,
        current_user=current_user,
        status=filters.status,
        limit=filters.limit,
        offset=filters.offset,
    )