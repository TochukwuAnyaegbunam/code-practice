from typing import Annotated

from fastapi import APIRouter, Path, Query

from todo_api.routers.invitations.dependencies import (
    CurrentUser,
    DatabaseSession,
)
from todo_api.schemas.invitations import (
    InvitationListQuery,
    InvitationListResponse,
)
from todo_api.services.invitations.list_invitations import (
    list_invitations as list_invitations_service,
)


router = APIRouter()


@router.get(
    "/{team_id}/invitations",
    response_model=InvitationListResponse,
)
async def list_team_invitations(
    team_id: Annotated[int, Path(gt=0)],
    filters: Annotated[InvitationListQuery, Query()],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await list_invitations_service(
        database=database,
        current_user=current_user,
        team_id=team_id,
        status=filters.status,
        limit=filters.limit,
        offset=filters.offset,
    )