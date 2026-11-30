from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.services.lists.mutations import apply_list_change
from todo_api.services.lists.permissions import get_managed_list
from todo_api.services.lists.resume_reminders import resume_list_reminders
from todo_api.services.transactions import commit_changes

async def restore_list(
    database: AsyncSession,
    list_id: int,
    current_user: User,
) -> TaskList:
    task_list = await get_managed_list(database, list_id, current_user)

    if task_list.archived_at is None:
        return task_list

    try:
        await apply_list_change(
            database,
            task_list,
            current_user,
            {"archived_at": None},
        )

        await resume_list_reminders(database,task_list.id)
        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise

    return task_list