from fastapi import APIRouter, status
from tdl.schemas.teams.team_create import TeamCreate
from tdl.schemas.teams.team_response import TeamResponse
from tdl.services.teams import team_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.post("/",response_model=TeamResponse,status_code=status.HTTP_201_CREATED)
async def create_team(
    team_data: TeamCreate,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await team_service.create_team(
        database=database,
        current_user=current_user,
        team_data=team_data,
    )
