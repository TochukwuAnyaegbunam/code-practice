from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tdl.models.task import Tasks
from tdl.models.user import User
from tdl.services.tasks.permissions import task_visibility_filter
from tdl.services.lists.permissions import get_visible_list
from tdl.services.tasks.list_helpers import task_list_filter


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
