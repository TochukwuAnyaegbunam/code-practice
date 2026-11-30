from fastapi import APIRouter

from todo_api.schemas.lists import ResponseList
from todo_api.services.lists.get_list import get_list
from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.get("/{list_id}", response_model=ResponseList)
async def get_task_list(
    list_id: int,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await get_list(database, list_id, current_user)