from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.services.tasks.permissions import task_visibility_filter
from todo_api.services.lists.permissions import get_visible_list
from todo_api.services.tasks.list_helpers import task_list_filter


async def list_tasks(
    database: AsyncSession,
    current_user: User,
    list_id: int | None = None,
    include_archived: bool = False,
) -> list[Tasks]:
    if list_id is not None:
        await get_visible_list(database, list_id, current_user)

    conditions = [task_visibility_filter(current_user)]

    if list_id is not None:
        conditions.append(Tasks.list_id == list_id)

    if not include_archived:
        conditions.append(task_list_filter(current_user, active_only=True))

    result = await database.scalars(
        select(Tasks).where(*conditions).order_by(Tasks.id)
    )
    return list(result.all())
