from datetime import datetime, timezone

from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.task_status import TaskStatus
from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.schemas.lists.list_summary_response import ListSummaryResponse
from todo_api.services.lists.exceptions import ListNotFoundError
from todo_api.services.lists.permissions import list_visibility_filter
from todo_api.services.soft_delete.task_is_live import task_is_live


async def get_list_summary(
    database: AsyncSession,
    list_id: int,
    current_user: User,
) -> ListSummaryResponse:
    now = int(datetime.now(timezone.utc).timestamp())

    overdue_task = and_(
        Tasks.due_at.is_not(None),
        Tasks.due_at < now,
        Tasks.Status != TaskStatus.RESOLVED.value,
    )

    statement = (
        select(
            TaskList.id.label("list_id"),
            func.count(Tasks.id).label("total"),
            func.count(
                case(
                    (Tasks.Status == TaskStatus.RESOLVED.value, 1),
                )
            ).label("resolved"),
            func.count(
                case(
                    (Tasks.Status == TaskStatus.PENDING.value, 1),
                )
            ).label("pending"),
            func.count(
                case(
                    (Tasks.Status == TaskStatus.POSTPONED.value, 1),
                )
            ).label("postponed"),
            func.count(
                case(
                    (Tasks.Status == TaskStatus.IN_PROGRESS.value, 1),
                )
            ).label("in_progress"),
            func.count(
                case(
                    (overdue_task, 1),
                )
            ).label("overdue"),
        ).select_from(TaskList).outerjoin(
            Tasks,
            and_(
                Tasks.list_id == TaskList.id,
                task_is_live(),
            ),
        ).where(
            TaskList.id == list_id,
            list_visibility_filter(current_user),
        ).group_by(TaskList.id)
    )

    result = await database.execute(statement)
    summary = result.mappings().one_or_none()

    if summary is None:
        raise ListNotFoundError()

    return ListSummaryResponse.model_validate(summary)
