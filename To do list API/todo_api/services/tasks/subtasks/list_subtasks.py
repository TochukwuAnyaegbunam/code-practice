from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.schemas.tasks import SubtaskListResponse
from todo_api.services.tasks.exceptions import TaskHierarchyError
from todo_api.services.tasks.permissions import (
    get_visible_task,
    task_visibility_filter,
)

async def list_subtasks(
    database: AsyncSession,
    parent_task_id: int,
    current_user: User,
    *,
    limit: int = 20,
    offset: int = 0,
) -> SubtaskListResponse:
    parent = await get_visible_task(
        database,
        parent_task_id,
        current_user,
    )

    if parent.parent_task_id is not None:
        raise TaskHierarchyError()

    conditions = (
        Tasks.parent_task_id == parent_task_id,
        task_visibility_filter(current_user),
    )

    total = await database.scalar(
        select(func.count(Tasks.id)).where(*conditions)
    )

    result = await database.scalars(
        select(Tasks)
        .where(*conditions)
        .order_by(Tasks.position, Tasks.id)
        .limit(limit)
        .offset(offset)
    )

    return SubtaskListResponse(
        items=list(result.all()),
        total=total or 0,
        limit=limit,
        offset=offset,
    )