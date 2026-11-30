from fastapi import APIRouter

from tdl.schemas.lists import RenameList, ResponseList
from tdl.services.lists.rename_list import rename_list
from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.patch("/{list_id}", response_model=ResponseList)
async def rename_task_list(
    list_id: int,
    list_data: RenameList,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await rename_list(database, list_id, current_user, list_data)