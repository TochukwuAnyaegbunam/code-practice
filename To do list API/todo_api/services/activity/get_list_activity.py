from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.activity_log import ActivityLog
from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.schemas.activity import ActivityLogPage, ActivityLogQuery
from todo_api.services.lists.permissions import (
    get_visible_list,
    list_visibility_filter,
)

from .get_activity_page import get_activity_page


async def get_list_activity(
    database: AsyncSession,
    list_id: int,
    current_user: User,
    query: ActivityLogQuery,
) -> ActivityLogPage:
    await get_visible_list(
        database,
        list_id,
        current_user,
    )

    visible_list = (
        select(TaskList.id)
        .where(
            TaskList.id == list_id,
            list_visibility_filter(current_user),
        )
        .correlate(None)
        .exists()
    )

    scope = and_(
        ActivityLog.list_id == list_id,
        visible_list,
    )

    return await get_activity_page(
        database,
        scope=scope,
        query=query,
    )