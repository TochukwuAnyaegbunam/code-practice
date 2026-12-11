from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.task import Tasks
from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.task_comment import TaskComment
from todo_api.models.task_list import TaskList

from .resource_models import RESOURCE_MODELS


async def get_restore_targets(
    database: AsyncSession,
    resource_type: TrashResourceType,
    resource: Any,
) -> dict[TrashResourceType, list[Any]]:
    targets = {kind: [] for kind in RESOURCE_MODELS}
    targets[resource_type] = [resource]
    batch_id = resource.deletion_batch_id

    if resource_type == TrashResourceType.TEAM:
        targets[TrashResourceType.LIST] = list((await database.scalars(
            select(TaskList).where(
                TaskList.team_id == resource.id,
                TaskList.deletion_batch_id == batch_id,
                TaskList.deleted_at.is_not(None),
            ).execution_options(populate_existing=True)
        )).all())
        list_ids = [item.id for item in targets[TrashResourceType.LIST]]
        task_scope = or_(Tasks.team_id == resource.id, Tasks.list_id.in_(list_ids))

    elif resource_type == TrashResourceType.LIST:
        task_scope = Tasks.list_id == resource.id

    elif resource_type == TrashResourceType.TASK and resource.parent_task_id is None:
        task_scope = or_(Tasks.id == resource.id, Tasks.parent_task_id == resource.id)

    else:
        task_scope = None

    if task_scope is not None:
        targets[TrashResourceType.TASK] = list((await database.scalars(
            select(Tasks).where(
                task_scope,
                Tasks.deletion_batch_id == batch_id,
                Tasks.deleted_at.is_not(None),
            ).execution_options(populate_existing=True)
        )).all())

    task_ids = [task.id for task in targets[TrashResourceType.TASK]]
    if task_ids:
        for kind, model in (
            (TrashResourceType.COMMENT, TaskComment),
            (TrashResourceType.ATTACHMENT, TaskAttachment),
        ):
            targets[kind] = list((await database.scalars(
                select(model).where(
                    model.task_id.in_(task_ids),
                    model.deletion_batch_id == batch_id,
                    model.deleted_at.is_not(None),
                ).execution_options(populate_existing=True)
            )).all())
    return targets
