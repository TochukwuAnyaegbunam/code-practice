from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.task_label import TaskLabel
from todo_api.models.user import User
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.schemas.tasks.task_search_query import TaskSearchQuery
from todo_api.schemas.tasks.task_search_response import TaskSearchResponse
from todo_api.services.lists.permissions import get_visible_list
from todo_api.services.tasks.list_helpers import task_list_filter
from todo_api.services.tasks.permissions import task_visibility_filter

from .get_due_date_bounds import get_due_date_bounds
from .build_task_sort import build_task_sort


async def search_tasks(
    database: AsyncSession,
    current_user: User,
    filters: TaskSearchQuery,
) -> TaskSearchResponse:
    if filters.list_id is not None:
        await get_visible_list(
            database,
            filters.list_id,
            current_user,
        )

    conditions = [
        task_visibility_filter(current_user),
    ]

    if filters.title is not None:
        conditions.append(
            Tasks.Name.icontains(
                filters.title,
                autoescape=True,
            )
        )

    if not filters.include_archived:
        conditions.append(
            task_list_filter(
                current_user,
                active_only=True,
            )
        )

    if filters.list_id is not None:
        conditions.append(
            Tasks.list_id == filters.list_id,
        )

    if filters.status is not None:
        conditions.append(
            Tasks.Status == filters.status.value,
        )

    if filters.assignee_id is not None:
        conditions.append(
            Tasks.user_id == filters.assignee_id,
        )

    if filters.priority is not None:
        conditions.append(
            Tasks.priority == filters.priority.value,
        )

    if filters.creator_id is not None:
        conditions.append(
            Tasks.creator_id == filters.creator_id,
        )

    if filters.label_id is not None:
        matching_label = (
            select(TaskLabel.task_id).where(
                TaskLabel.task_id == Tasks.id,
                TaskLabel.label_id == filters.label_id,
            ).correlate(Tasks).exists()
        )

        conditions.append(matching_label)

    if filters.due_date is not None:
        start, end = get_due_date_bounds(
            filters.due_date,
            current_user.timezone,
        )

        conditions.extend(
            [
                Tasks.due_at >= start.timestamp(),
                Tasks.due_at < end.timestamp(),
            ]
        )

    if filters.due_from is not None:
        conditions.append(
            Tasks.due_at >= filters.due_from.timestamp(),
        )

    if filters.due_to is not None:
        conditions.append(
            Tasks.due_at < filters.due_to.timestamp(),
        )

    total = await database.scalar(
        select(func.count(Tasks.id)).where(*conditions)
    )

    result = await database.scalars(
        select(Tasks)
        .where(*conditions)
        .order_by(*build_task_sort(filters))
        .limit(filters.limit)
        .offset(filters.offset)
        .execution_options(populate_existing=True)
    )

    return TaskSearchResponse(
        items=[
            TaskResponse.model_validate(task)
            for task in result.all()
        ],
        total=total or 0,
        limit=filters.limit,
        offset=filters.offset,
    )