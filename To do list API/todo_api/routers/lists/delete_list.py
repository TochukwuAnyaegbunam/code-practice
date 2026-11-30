from fastapi import APIRouter, Response, status

from todo_api.services.lists.delete_list import delete_list
from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.delete("/{list_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task_list(
    list_id: int,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    await delete_list(database, list_id, current_user)

    return Response(status_code=status.HTTP_204_NO_CONTENT)