from sqlalchemy.ext.asyncio import AsyncSession

from tdl.models.task_list import TaskList
from tdl.models.user import User
from tdl.schemas.lists import RenameList
from tdl.services.lists.mutations import apply_list_change
from tdl.services.lists.permissions import get_active_list
from tdl.services.transactions import commit_changes

async def rename_list(
    database: AsyncSession,
    list_id: int,
    current_user: User,
    list_data: RenameList,
) -> TaskList:
    task_list = await get_active_list(
        database,
        list_id,
        current_user,
        require_management=True,
    )

    if task_list.name == list_data.name:
        return task_list

    try:
        await apply_list_change(
            database,
            task_list,
            current_user,
            {"name": list_data.name},
        )
        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise

    return task_list