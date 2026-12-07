from sqlalchemy import and_, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.activity_log import ActivityLog
from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.schemas.activity import ActivityLogPage, ActivityLogQuery
from todo_api.services.lists.permissions import list_visibility_filter
from todo_api.services.tasks.permissions import (
    get_visible_task,
    task_visibility_filter,
)

from .get_activity_page import get_activity_page


async def get_task_activity(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    query: ActivityLogQuery,
) -> ActivityLogPage:
    await get_visible_task(
        database,
        task_id,
        current_user,
    )

    visible_task = (
        select(Tasks.id)
        .where(
            Tasks.id == task_id,
            task_visibility_filter(current_user),
        )
        .correlate(None)
        .exists()
    )

    if current_user.is_admin:
        history_access = true()

    else:
        visible_history_list = (
            select(TaskList.id)
            .where(
                TaskList.id == ActivityLog.list_id,
                list_visibility_filter(current_user),
            )
            .correlate(ActivityLog)
            .exists()
        )

        visible_unlisted_task = (
            select(Tasks.id)
            .where(
                Tasks.id == task_id,
                Tasks.list_id.is_(None),
                task_visibility_filter(current_user),
            )
            .correlate(None)
            .exists()
        )

        history_access = or_(
            visible_history_list,
            and_(
                ActivityLog.list_id.is_(None),
                visible_unlisted_task,
            ),
        )

    scope = and_(
        ActivityLog.task_id == task_id,
        visible_task,
        history_access,
    )

    return await get_activity_page(
        database,
        scope=scope,
        query=query,
    )