from copy import deepcopy
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.activity_log import ActivityLog


async def record_activity(
    database: AsyncSession,
    *,
    action: str,
    actor_id: int | None,
    list_id: int | None = None,
    task_id: int | None = None,
    data: dict[str, Any] | None = None,
) -> ActivityLog:
    if list_id is None and task_id is None:
        raise ValueError("Activity must belong to a list or task")

    action = action.strip()

    if not action or len(action) > 64:
        raise ValueError("Activity action must contain 1 to 64 characters")

    activity = ActivityLog(
        action=action,
        actor_id=actor_id,
        list_id=list_id,
        task_id=task_id,
        data=deepcopy(data) if data is not None else {},
    )

    database.add(activity)
    await database.flush()

    return activity