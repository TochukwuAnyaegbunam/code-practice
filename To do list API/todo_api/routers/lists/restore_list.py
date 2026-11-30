from fastapi import APIRouter

from todo_api.schemas.lists import ResponseList
from todo_api.services.lists.restore_list import restore_list

from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.post("/{list_id}/restore", response_model=ResponseList)
async def restore_task_list(
    list_id: int,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await restore_list(database, list_id, current_user)