from fastapi import APIRouter, Response, status
from todo_api.services.tasks.task_service.delete_task import delete_task as delete_task_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    await delete_task_service(
        database=database,
        task_id=task_id,
        current_user=current_user
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
