from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.label import Label
from todo_api.models.task import Tasks
from todo_api.models.task_label import TaskLabel
from todo_api.models.user import User
from todo_api.schemas.labels import LabelListResponse
from todo_api.services.tasks.permissions import (
    get_visible_task,
    task_visibility_filter,
)

async def list_task_labels(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    *,
    limit: int = 20,
    offset: int = 0,
) -> LabelListResponse:
    await get_visible_task(
        database,
        task_id,
        current_user,
    )

    matching_scope = or_(
        and_(
            Tasks.team_id.is_(None),
            Label.team_id.is_(None),
            Label.owner_id == Tasks.owner_id,
        ),
        and_(
            Tasks.team_id.is_not(None),
            Label.team_id == Tasks.team_id,
        ),
    )

    query = (
        select(Label).join(
            TaskLabel,
            TaskLabel.label_id == Label.id,
        ).join(
            Tasks,
            Tasks.id == TaskLabel.task_id,
        ).where(
            Tasks.id == task_id,
            task_visibility_filter(current_user),
            matching_scope,
        )
    )

    total = await database.scalar(
        select(func.count()).select_from(query.subquery())
    )

    result = await database.scalars(
        query
        .order_by(Label.name_key, Label.id)
        .limit(limit)
        .offset(offset)
        .execution_options(populate_existing=True)
    )

    return LabelListResponse(
        items=list(result.all()),
        total=total or 0,
        limit=limit,
        offset=offset,
    )