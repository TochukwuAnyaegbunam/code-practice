from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.schemas.lists import PageResponseList, ResponseList
from todo_api.services.lists.permissions import list_visibility_filter

async def record_lists(
    database: AsyncSession,
    current_user: User,
    state: Literal["active", "archived", "all"],
    team_id: int | None,
    limit: int,
    offset: int,
) -> PageResponseList:
    conditions = [list_visibility_filter(current_user)]

    if state == "active":
        conditions.append(TaskList.archived_at.is_(None))
    elif state == "archived":
        conditions.append(TaskList.archived_at.is_not(None))

    if team_id is not None:
        conditions.append(TaskList.team_id == team_id)

    total = await database.scalar(
        select(func.count()).select_from(TaskList).where(*conditions)
    )

    result = await database.scalars(
        select(TaskList).where(*conditions)
        .order_by(TaskList.created_at.desc(), TaskList.id.desc()).limit(limit)
        .offset(offset)
    )

    return PageResponseList(
        items=[
            ResponseList.model_validate(task_list)
            for task_list in result.all()
        ],
        total=total or 0,
        limit=limit,
        offset=offset,
    )