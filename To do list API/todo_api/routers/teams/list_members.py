from fastapi import APIRouter
from todo_api.schemas.teams.team_member_response import TeamMemberResponse
from todo_api.services.teams import members_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.get("/{team_id}/members",response_model=list[TeamMemberResponse])
async def list_team_members(
    team_id: int,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await members_service.list_members(
        database=database,
        team_id=team_id,
        current_user=current_user,
    )
