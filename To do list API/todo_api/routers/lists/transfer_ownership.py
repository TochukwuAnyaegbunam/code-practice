from fastapi import APIRouter

from todo_api.schemas.lists import (
    ListOwnershipTransfer,
    ResponseList,
)
from todo_api.services.lists.transfer_ownership import (
    transfer_list_ownership as transfer_list_ownership_service,
)

from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.patch(
    "/{list_id}/owner",
    response_model=ResponseList,
)
async def transfer_list_owner(
    list_id: int,
    transfer_data: ListOwnershipTransfer,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await transfer_list_ownership_service(
        database=database,
        list_id=list_id,
        current_user=current_user,
        transfer_data=transfer_data,
    )