from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.services.tasks.permissions import get_visible_task


async def get_task(
    database: AsyncSession,
    task_id: int,
    current_user: User,
) -> Tasks:
    return await get_visible_task(database, task_id, current_user)
