from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.services.notifications.reminder_service import cancel_task_reminders
from todo_api.services.tasks.permissions import (get_visible_task, 
    require_task_manager, 
    task_management_filter, 
    task_visibility_filter
)
from todo_api.services.transactions import commit_changes
from todo_api.services.tasks.list_helpers import require_task_list_editable, task_list_filter
from todo_api.models.task_comment import TaskComment
from todo_api.models.task_attachment import TaskAttachment
from todo_api.services.tasks.attachments.queue_attachment_cleanup import (
    queue_attachment_cleanup,
)
from todo_api.services.notifications.purge_comment_notifications import purge_comment_notifications

from .execute_task_change import execute_task_change


async def delete_task(
    database: AsyncSession,
    task_id: int,
    current_user: User,
) -> None:
    task = await get_visible_task(database, task_id, current_user)
    await require_task_manager(database, task_id, current_user)
    await require_task_list_editable(database, task, current_user)

    statement = delete(Tasks).where(
        Tasks.id == task_id,
        task_visibility_filter(current_user),
        task_management_filter(current_user),
        task_list_filter(current_user,active_only=True,require_editing=True),
    )

    try:
        await purge_comment_notifications(
            database,
            select(TaskComment.id).where(
                TaskComment.task_id == task_id,
            ),
        )

        await queue_attachment_cleanup(
            database,
            select(TaskAttachment.storage_key).where(
                TaskAttachment.task_id == task_id,
            ),
        )
        
        await execute_task_change(database, statement, conflict_on_failure=True)
        await cancel_task_reminders(database, task_id)
        await commit_changes(database)
    except Exception:
        await database.rollback()
        raise
