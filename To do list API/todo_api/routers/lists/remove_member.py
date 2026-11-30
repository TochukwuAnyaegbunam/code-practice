from fastapi import APIRouter, Response, status

from todo_api.services.lists.members.remove_member import (
    remove_member as remove_member_service,
)

from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.delete(
    "/{list_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_list_member(
    list_id: int,
    user_id: int,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    await remove_member_service(
        database=database,
        list_id=list_id,
        current_user=current_user,
        user_id=user_id,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)