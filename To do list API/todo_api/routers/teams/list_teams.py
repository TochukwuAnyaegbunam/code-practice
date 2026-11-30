from fastapi import APIRouter
from todo_api.schemas.teams.team_response import TeamResponse
from todo_api.services.teams import team_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.get("/", response_model=list[TeamResponse])
async def list_my_teams(
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await team_service.list_teams(
        database=database,
        current_user=current_user,
    )
