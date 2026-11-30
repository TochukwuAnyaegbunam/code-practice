from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.notifications import Notification
from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.models.task_attachment import TaskAttachment
from todo_api.services.tasks.attachments.queue_attachment_cleanup import (
    queue_attachment_cleanup,
)
from todo_api.services.lists.exceptions import ListConflictError
from todo_api.services.lists.permissions import (
    get_managed_list,
    list_management_filter,
    list_visibility_filter,
)
from todo_api.services.transactions import commit_changes

async def delete_list(
    database: AsyncSession,
    list_id: int,
    current_user: User,
) -> None:
    task_list = await get_managed_list(database, list_id, current_user)
    task_ids = select(Tasks.id).where(Tasks.list_id == list_id)
    
    try:
        for model in (NotificationDelivery, Notification):
            await database.execute(
                delete(model).where(
                    model.data["task_id"].as_integer().in_(task_ids),
                ),
                execution_options={"synchronize_session": False},
            )

        await queue_attachment_cleanup(
            database,
            select(TaskAttachment.storage_key).where(
                TaskAttachment.task_id.in_(task_ids),
            ),
        )

        result = await database.execute(
            delete(TaskList).where(
                TaskList.id == list_id,
                TaskList.version == task_list.version,
                list_visibility_filter(current_user),
                list_management_filter(current_user),
            ),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise ListConflictError()

        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise