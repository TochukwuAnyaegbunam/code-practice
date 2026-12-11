from typing import Any, Literal

from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.services.activity import record_activity
from todo_api.services.audit import record_audit


async def record_soft_deletion(
    database: AsyncSession,
    *,
    target_type: Literal["task", "list", "team", "comment", "attachment"],
    target_id: int,
    actor_id: int,
    values: dict[str, Any],
    reason: str,
    list_id: int | None = None,
    team_id: int | None = None,
    task_id: int | None = None,
    data: dict[str, Any] | None = None,
) -> None:
    action = {
        "task": "task.soft_deleted",
        "list": "list.soft_deleted",
        "team": "team.soft_deleted",
        "comment": "task.comment_soft_deleted",
        "attachment": "task.attachment_soft_deleted",
    }[target_type]

    details = dict(data) if data is not None else {}
    details.update(
        deletion_mode="soft",
        deleted_at=values["deleted_at"],
        purge_after=values["purge_after"],
        deletion_batch_id=values["deletion_batch_id"],
        reason=reason,
    )

    if task_id is not None:
        details["task_id"] = task_id

    await record_audit(
        database,
        action=action,
        target_type=target_type,
        target_id=target_id,
        actor_id=actor_id,
        list_id=list_id,
        team_id=team_id,
        data=details,
    )

    if list_id is not None or task_id is not None:
        await record_activity(
            database,
            action=action,
            actor_id=actor_id,
            list_id=list_id,
            task_id=task_id,
            data=details,
        )
