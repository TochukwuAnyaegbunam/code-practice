from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.user import User
from todo_api.schemas.trash import TrashPage, TrashQuery

from .exceptions import TrashPermissionError
from .permissions import trash_actor_filter, trash_permission_filter
from .resource_models import RESOURCE_MODELS
from .to_trash_item import to_trash_item


async def list_trash(
    database: AsyncSession,
    resource_type: TrashResourceType,
    current_user: User,
    query: TrashQuery,
) -> TrashPage:
    allowed = await database.scalar(select(trash_actor_filter(current_user)))
    if not allowed:
        raise TrashPermissionError()

    model = RESOURCE_MODELS[resource_type]
    conditions = [
        model.deleted_at.is_not(None),
        trash_actor_filter(current_user),
        trash_permission_filter(resource_type, current_user),
    ]

    total = await database.scalar(
        select(func.count()).select_from(model).where(*conditions)
    )
    records = await database.scalars(
        select(model)
        .where(*conditions)
        .order_by(model.deleted_at.desc(), model.id.desc())
        .limit(query.limit)
        .offset(query.offset)
        .execution_options(populate_existing=True)
    )
    return TrashPage(
        resource_type=resource_type,
        items=[to_trash_item(resource_type, resource) for resource in records.all()],
        total=total or 0,
        limit=query.limit,
        offset=query.offset,
    )
