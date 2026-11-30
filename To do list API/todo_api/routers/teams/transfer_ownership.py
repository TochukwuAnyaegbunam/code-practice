from fastapi import APIRouter

from todo_api.schemas.teams.team_ownership_transfer import TeamOwnershipTransfer
from todo_api.schemas.teams.team_response import TeamResponse
from todo_api.services.teams.transfer_ownership import transfer_team_ownership

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.put("/{team_id}/ownership", response_model=TeamResponse)
async def transfer_team_owner(
    team_id: int,
    transfer_data: TeamOwnershipTransfer,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await transfer_team_ownership(
        database=database,
        team_id=team_id,
        current_user=current_user,
        transfer_data=transfer_data,
    )
