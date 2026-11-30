from fastapi import APIRouter, status, Response
from tdl.services.teams import members_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.delete("/{team_id}/members/{user_id}",status_code=status.HTTP_204_NO_CONTENT)
async def remove_team_member(
    team_id: int,
    user_id: int,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    await members_service.remove_member(
        database=database,
        team_id=team_id,
        member_id=user_id,
        current_user=current_user,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
