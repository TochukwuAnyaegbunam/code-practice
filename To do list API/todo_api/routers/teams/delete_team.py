from typing import Annotated

from fastapi import APIRouter, Path, Response, status

from todo_api.services.teams.delete_team import delete_team as delete_team_service

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.delete(
    "/{team_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_team(
    team_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    await delete_team_service(
        database=database,
        team_id=team_id,
        current_user=current_user,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
