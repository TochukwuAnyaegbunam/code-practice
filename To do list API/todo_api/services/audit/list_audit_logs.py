from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.audit_log import AuditLog
from todo_api.models.user import User
from todo_api.schemas.audit import (
    AuditLogPage,
    AuditLogQuery,
    AuditLogResponse,
)

from .permissions import audit_admin_filter, require_audit_admin


async def list_audit_logs(
    database: AsyncSession,
    current_user: User,
    query: AuditLogQuery,
) -> AuditLogPage:
    await require_audit_admin(database, current_user)

    conditions = [audit_admin_filter(current_user)]

    filters = {
        "actor_id": query.actor_id,
        "action": query.action,
        "target_type": query.target_type,
        "target_id": query.target_id,
        "list_id": query.list_id,
        "team_id": query.team_id,
    }

    for field, value in filters.items():
        if value is not None:
            conditions.append(getattr(AuditLog, field) == value)

    if query.created_from is not None:
        conditions.append(
            AuditLog.created_at >= query.created_from.timestamp()
        )

    if query.created_before is not None:
        conditions.append(
            AuditLog.created_at < query.created_before.timestamp()
        )

    total = await database.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(*conditions)
    )

    records = await database.scalars(
        select(AuditLog)
        .where(*conditions)
        .order_by(
            AuditLog.created_at.desc(),
            AuditLog.id.desc(),
        )
        .limit(query.limit)
        .offset(query.offset)
    )

    return AuditLogPage(
        items=[
            AuditLogResponse.model_validate(record)
            for record in records.all()
        ],
        total=total or 0,
        limit=query.limit,
        offset=query.offset,
    )