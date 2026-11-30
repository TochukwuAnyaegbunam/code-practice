from sqlalchemy.ext.asyncio import AsyncSession

from tdl.models.task_list import TaskList
from tdl.models.user import User
from tdl.services.lists.permissions import get_visible_list

async def get_list(
    database: AsyncSession,
    list_id: int,
    current_user: User,
) -> TaskList:
    return await get_visible_list(database, list_id, current_user)