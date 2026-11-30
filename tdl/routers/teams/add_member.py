from fastapi import APIRouter, status
from tdl.schemas.teams.team_member_add import TeamMemberAdd
from tdl.schemas.teams.team_member_response import TeamMemberResponse
from tdl.services.teams import members_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.post("/{team_id}/members",response_model=TeamMemberResponse,status_code=status.HTTP_201_CREATED)
async def add_team_member(
    team_id: int,
    member_data: TeamMemberAdd,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await members_service.add_member(
        database=database,
        team_id=team_id,
        current_user=current_user,
        member_data=member_data,
    )
