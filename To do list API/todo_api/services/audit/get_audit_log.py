from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.audit_log import AuditLog
from todo_api.models.user import User
from todo_api.schemas.audit import AuditLogResponse

from .exceptions import AuditNotFoundError
from .permissions import audit_admin_filter, require_audit_admin


async def get_audit_log(
    database: AsyncSession,
    audit_id: str,
    current_user: User,
) -> AuditLogResponse:
    await require_audit_admin(database, current_user)

    record = await database.scalar(
        select(AuditLog).where(
            AuditLog.id == audit_id,
            audit_admin_filter(current_user),
        )
    )

    if record is None:
        raise AuditNotFoundError()

    return AuditLogResponse.model_validate(record)