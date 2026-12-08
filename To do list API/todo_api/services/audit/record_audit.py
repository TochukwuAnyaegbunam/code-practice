from copy import deepcopy
from typing import Any

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.audit_log import AuditLog


async def record_audit(
    database: AsyncSession,
    *,
    action: str,
    target_type: str,
    target_id: int | str,
    actor_id: int | None,
    list_id: int | None = None,
    team_id: int | None = None,
    data: dict[str, Any] | None = None,
) -> None:
    action = action.strip()
    target_type = target_type.strip()

    if not action or len(action) > 64:
        raise ValueError("Audit action must contain 1 to 64 characters")

    if not target_type or len(target_type) > 40:
        raise ValueError("Target type must contain 1 to 40 characters")

    if isinstance(target_id, bool) or not isinstance(target_id, (int, str)):
        raise ValueError("Target ID must be an integer or string")

    if isinstance(target_id, int) and target_id <= 0:
        raise ValueError("Target ID must be positive")

    target_reference = str(target_id).strip()

    if not target_reference or len(target_reference) > 64:
        raise ValueError("Target ID must contain 1 to 64 characters")

    references = {
        "actor_id": actor_id,
        "list_id": list_id,
        "team_id": team_id,
    }

    for field, value in references.items():
        if value is not None and (
            type(value) is not int or value <= 0
        ):
            raise ValueError(f"{field} must be a positive integer")

    await database.execute(
        insert(AuditLog).values(
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_reference,
            list_id=list_id,
            team_id=team_id,
            data=deepcopy(data) if data is not None else {},
        )
    )