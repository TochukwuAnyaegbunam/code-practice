from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.services.trash.resource_models import RESOURCE_MODELS

from .retention_purge_filter import retention_purge_filter


async def pick_retention_candidate(
    database: AsyncSession,
    now: int,
) -> tuple[TrashResourceType, Any] | None:
    for kind in (
        TrashResourceType.ATTACHMENT,
        TrashResourceType.COMMENT,
        TrashResourceType.TASK,
        TrashResourceType.LIST,
        TrashResourceType.TEAM,
    ):
        model = RESOURCE_MODELS[kind]
        resource = await database.scalar(
            select(model)
            .where(retention_purge_filter(kind, now))
            .order_by(model.purge_after, model.id)
            .limit(1)
            .execution_options(populate_existing=True)
        )
        if resource is not None:
            return kind, resource
    return None
