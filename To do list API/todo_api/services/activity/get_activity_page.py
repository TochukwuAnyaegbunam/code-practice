from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.activity_log import ActivityLog
from todo_api.schemas.activity import (
    ActivityLogPage,
    ActivityLogQuery,
    ActivityLogResponse,
)


async def get_activity_page(
    database: AsyncSession,
    *,
    scope: ColumnElement[bool],
    query: ActivityLogQuery,
) -> ActivityLogPage:
    total = await database.scalar(
        select(func.count())
        .select_from(ActivityLog)
        .where(scope)
    )

    entries = await database.scalars(
        select(ActivityLog)
        .where(scope)
        .order_by(
            ActivityLog.created_at.desc(),
            ActivityLog.id.desc(),
        )
        .limit(query.limit)
        .offset(query.offset)
    )

    return ActivityLogPage(
        items=[
            ActivityLogResponse.model_validate(entry)
            for entry in entries.all()
        ],
        total=total or 0,
        limit=query.limit,
        offset=query.offset,
    )