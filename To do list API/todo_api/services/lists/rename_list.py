from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.schemas.lists import RenameList
from todo_api.services.activity import record_activity
from todo_api.services.lists.mutations import apply_list_change
from todo_api.services.lists.permissions import get_active_list
from todo_api.services.transactions import commit_changes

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

    previous_name = task_list.name

    try:
        await apply_list_change(
            database,
            task_list,
            current_user,
            {"name": list_data.name},
        )
        await record_activity(
            database,
            action="list.renamed",
            actor_id=current_user.id,
            list_id=task_list.id,
            data={
                "before": {"name": previous_name},
                "after": {"name": task_list.name},
            },
        )
        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise

    return task_list
