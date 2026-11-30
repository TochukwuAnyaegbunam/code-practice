from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from tdl.models.task_list import TaskList
from tdl.models.user import User
from tdl.services.lists.mutations import apply_list_change
from tdl.services.lists.permissions import get_managed_list
from tdl.services.lists.pause_reminders import pause_list_reminders
from tdl.services.transactions import commit_changes

async def archive_list(
    database: AsyncSession,
    list_id: int,
    current_user: User,
) -> TaskList:
    task_list = await get_managed_list(database, list_id, current_user)

    if task_list.archived_at is not None:
        return task_list

    try:
        await apply_list_change(
            database,
            task_list,
            current_user,
            {"archived_at": int(datetime.now(timezone.utc).timestamp())},
        )

        await pause_list_reminders(database,task_list.id)
        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise

    return task_list