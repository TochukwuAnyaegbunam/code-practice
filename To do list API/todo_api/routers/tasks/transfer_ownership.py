from fastapi import APIRouter

from todo_api.schemas.tasks.task_ownership_transfer import TaskOwnershipTransfer
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.services.tasks.transfer_ownership import transfer_task_ownership

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.put("/{task_id}/ownership", response_model=TaskResponse)
async def transfer_task_owner(
    task_id: int,
    transfer_data: TaskOwnershipTransfer,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await transfer_task_ownership(
        database=database,
        task_id=task_id,
        current_user=current_user,
        transfer_data=transfer_data,
    )
