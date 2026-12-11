from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.user import User

from .exceptions import (
    TrashConflictError,
    TrashNotFoundError,
    TrashRetentionExpiredError,
)
from .permissions import trash_actor_filter, trash_permission_filter
from .resource_models import RESOURCE_MODELS


async def lock_trashed_resource(
    database: AsyncSession,
    resource_type: TrashResourceType,
    resource_id: int,
    current_user: User,
) -> Any:
    model = RESOURCE_MODELS[resource_type]
    access = [
        model.id == resource_id,
        model.deleted_at.is_not(None),
        trash_actor_filter(current_user),
        trash_permission_filter(resource_type, current_user),
    ]
    resource = await database.scalar(
        select(model).where(*access).execution_options(populate_existing=True)
    )
    if resource is None:
        raise TrashNotFoundError()

    now = int(datetime.now(timezone.utc).timestamp())
    if resource.purge_after <= now:
        raise TrashRetentionExpiredError()

    conditions = [
        *access,
        model.deleted_at == resource.deleted_at,
        model.deletion_batch_id == resource.deletion_batch_id,
        model.purge_after == resource.purge_after,
        model.purge_after > now,
    ]
    values = {"deleted_at": model.deleted_at}
    if hasattr(model, "updated_at"):
        values["updated_at"] = model.updated_at
    for field in ("version", "schedule_version"):
        if hasattr(model, field):
            conditions.append(getattr(model, field) == getattr(resource, field))

    changed = await database.execute(
        update(model).where(*conditions).values(**values),
        execution_options={"synchronize_session": False},
    )
    if changed.rowcount != 1:
        raise TrashConflictError()
    return resource
