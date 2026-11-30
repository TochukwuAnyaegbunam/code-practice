from fastapi import APIRouter, status

from todo_api.schemas.lists import CreateList, ResponseList
from todo_api.services.lists.create_list import create_list
from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.post(
    "/",
    response_model=ResponseList,
    status_code=status.HTTP_201_CREATED,
)
async def create_task_list(
    list_data: CreateList,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await create_list(database, current_user, list_data)