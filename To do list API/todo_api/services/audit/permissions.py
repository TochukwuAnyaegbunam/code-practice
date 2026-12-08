from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.user import User

from .exceptions import AuditPermissionError


def audit_admin_filter(
    current_user: User,
) -> ColumnElement[bool]:
    return (
        select(User.id)
        .where(
            User.id == current_user.id,
            User.is_admin.is_(True),
            User.is_active.is_(True),
            User.email_verified.is_(True),
            User.token_version == current_user.token_version,
        )
        .correlate(None)
        .exists()
    )


async def require_audit_admin(
    database: AsyncSession,
    current_user: User,
) -> None:
    permitted = await database.scalar(
        select(audit_admin_filter(current_user))
    )

    if not permitted:
        raise AuditPermissionError()