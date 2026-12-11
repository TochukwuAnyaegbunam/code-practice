from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.task import Tasks
from todo_api.services.audit import record_audit


async def record_retention_purge(
    database: AsyncSession,
    resource_type: TrashResourceType,
    resource: Any,
    now: int,
) -> None:
    task_id = (
        resource.id if resource_type == TrashResourceType.TASK
        else getattr(resource, "task_id", None)
    )
    list_id = (
        resource.id if resource_type == TrashResourceType.LIST
        else getattr(resource, "list_id", None)
    )
    team_id = (
        resource.id if resource_type == TrashResourceType.TEAM
        else getattr(resource, "team_id", None)
    )
    if resource_type in (TrashResourceType.COMMENT, TrashResourceType.ATTACHMENT):
        task = await database.get(Tasks, task_id, populate_existing=True)
        if task is not None:
            list_id, team_id = task.list_id, task.team_id

    action = {
        TrashResourceType.TASK: "task.purged",
        TrashResourceType.LIST: "list.purged",
        TrashResourceType.TEAM: "team.purged",
        TrashResourceType.COMMENT: "task.comment_purged",
        TrashResourceType.ATTACHMENT: "task.attachment_purged",
    }[resource_type]

    details = {
        "reason": "retention_expired",
        "deleted_at": resource.deleted_at,
        "purge_after": resource.purge_after,
        "deletion_batch_id": resource.deletion_batch_id,
        "deleted_by_id": resource.deleted_by_id,
        "purged_at": now,
    }
    if task_id is not None:
        details["task_id"] = task_id
    for field in ("owner_id", "parent_task_id"):
        if hasattr(resource, field):
            details[field] = getattr(resource, field)

    await record_audit(
        database,
        action=action,
        target_type=resource_type.value,
        target_id=resource.id,
        actor_id=None,
        list_id=list_id,
        team_id=team_id,
        data=details,
    )
