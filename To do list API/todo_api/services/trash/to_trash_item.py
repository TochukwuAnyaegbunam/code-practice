from datetime import datetime, timezone
from typing import Any

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.schemas.trash import TrashItem


def to_trash_item(
    resource_type: TrashResourceType,
    resource: Any,
) -> TrashItem:
    if resource_type == TrashResourceType.TASK:
        label = resource.Name
    elif resource_type in (TrashResourceType.LIST, TrashResourceType.TEAM):
        label = resource.name
    elif resource_type == TrashResourceType.ATTACHMENT:
        label = resource.original_filename
    else:
        label = f"Comment #{resource.id}"

    task_id = (
        resource.id
        if resource_type == TrashResourceType.TASK
        else getattr(resource, "task_id", None)
    )

    return TrashItem(
        resource_type=resource_type,
        id=resource.id,
        label=label,
        deleted_at=resource.deleted_at,
        purge_after=resource.purge_after,
        deleted_by_id=resource.deleted_by_id,
        deletion_batch_id=resource.deletion_batch_id,
        retention_expired=(
            resource.purge_after <= int(datetime.now(timezone.utc).timestamp())
        ),
        team_id=(
            resource.id if resource_type == TrashResourceType.TEAM
            else getattr(resource, "team_id", None)
        ),
        list_id=(
            resource.id
            if resource_type == TrashResourceType.LIST
            else getattr(resource, "list_id", None)
        ),
        task_id=task_id,
        parent_task_id=getattr(resource, "parent_task_id", None),
    )
