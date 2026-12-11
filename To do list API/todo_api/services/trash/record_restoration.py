from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.task import Tasks
from todo_api.services.activity import record_activity
from todo_api.services.audit import record_audit


async def record_restoration(
    database: AsyncSession,
    resource_type: TrashResourceType,
    resource: Any,
    actor_id: int,
    before: dict[str, Any],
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
        list_id, team_id = task.list_id, task.team_id

    action = {
        TrashResourceType.TASK: "task.restored",
        TrashResourceType.LIST: "list.restored",
        TrashResourceType.TEAM: "team.restored",
        TrashResourceType.COMMENT: "task.comment_restored",
        TrashResourceType.ATTACHMENT: "task.attachment_restored",
    }[resource_type]
    fields = ("owner_id", "user_id", "team_id", "list_id", "parent_task_id", "position")
    details = {
        "deletion_batch_id": before["deletion_batch_id"],
        "deleted_at": before["deleted_at"],
        "purge_after": before["purge_after"],
        "before": {field: before[field] for field in fields if field in before},
        "after": {field: getattr(resource, field) for field in fields if hasattr(resource, field)},
        "removed_label_ids": before.get("removed_label_ids", []),
    }
    if task_id is not None:
        details["task_id"] = task_id
    if resource_type in (TrashResourceType.COMMENT, TrashResourceType.ATTACHMENT):
        details[f"{resource_type.value}_id"] = resource.id

    await record_audit(
        database, action=action, target_type=resource_type.value,
        target_id=resource.id, actor_id=actor_id,
        list_id=list_id, team_id=team_id, data=details,
    )
    if list_id is not None or task_id is not None:
        await record_activity(
            database, action=action, actor_id=actor_id,
            list_id=list_id, task_id=task_id, data=details,
        )

    if (
        resource_type == TrashResourceType.TASK
        and before["owner_id"] != resource.owner_id
    ):
        ownership = {
            "reason": "restore_scope_reconciled",
            "before": {"owner_id": before["owner_id"]},
            "after": {"owner_id": resource.owner_id},
        }
        await record_audit(
            database, action="task.ownership_transferred", target_type="task",
            target_id=resource.id, actor_id=actor_id,
            list_id=list_id, team_id=team_id, data=ownership,
        )
        await record_activity(
            database, action="task.ownership_transferred", actor_id=actor_id,
            list_id=list_id, task_id=task_id, data=ownership,
        )
