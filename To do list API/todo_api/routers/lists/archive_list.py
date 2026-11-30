from fastapi import APIRouter

from todo_api.schemas.lists import ResponseList
from todo_api.services.lists.archive_list import archive_list
from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.post("/{list_id}/archive", response_model=ResponseList)
async def archive_task_list(
    list_id: int,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await archive_list(database, list_id, current_user)