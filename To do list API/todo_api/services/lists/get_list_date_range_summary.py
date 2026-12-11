from sqlalchemy import and_, case, distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.task_status import TaskStatus
from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.task_status_history import TaskStatusHistory
from todo_api.models.user import User
from todo_api.schemas.lists.list_date_range_query import ListDateRangeQuery
from todo_api.schemas.lists.list_date_range_summary_response import (
    ListDateRangeSummaryResponse,
)
from todo_api.services.lists.exceptions import ListNotFoundError
from todo_api.services.lists.permissions import list_visibility_filter
from todo_api.services.soft_delete.task_is_live import task_is_live

from .get_summary_date_bounds import get_summary_date_bounds


async def get_list_date_range_summary(
    database: AsyncSession,
    list_id: int,
    current_user: User,
    date_range: ListDateRangeQuery,
) -> ListDateRangeSummaryResponse:
    timezone_name = current_user.timezone

    start, end = get_summary_date_bounds(
        date_range.date_from,
        date_range.date_to,
        timezone_name,
    )

    status_counts = []

    for status in TaskStatus:
        matching_task_id = case(
            (
                TaskStatusHistory.to_status == status.value,
                TaskStatusHistory.task_id,
            )
        )

        status_counts.append(
            func.count(
                distinct(matching_task_id)
            ).label(status.value)
        )

    live_history_task = (
        select(Tasks.id)
        .where(
            Tasks.id == TaskStatusHistory.task_id,
            task_is_live(),
        )
        .correlate(TaskStatusHistory)
        .exists()
    )

    matching_history = and_(
        TaskStatusHistory.list_id == TaskList.id,
        TaskStatusHistory.changed_at >= start.timestamp(),
        TaskStatusHistory.changed_at < end.timestamp(),
        live_history_task,
    )

    statement = (
        select(
            TaskList.id.label("list_id"),
            func.count(
                distinct(TaskStatusHistory.task_id)
            ).label("total"),
            *status_counts,
        )
        .select_from(TaskList)
        .outerjoin(
            TaskStatusHistory,
            matching_history,
        )
        .where(
            TaskList.id == list_id,
            list_visibility_filter(current_user),
        )
        .group_by(TaskList.id)
    )

    result = await database.execute(statement)
    summary = result.mappings().one_or_none()

    if summary is None:
        raise ListNotFoundError()

    payload = dict(summary)

    payload.update(
        date_from=date_range.date_from,
        date_to=date_range.date_to,
        timezone=timezone_name,
    )

    return ListDateRangeSummaryResponse.model_validate(payload)
