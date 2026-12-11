from sqlalchemy import and_, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql.elements import ColumnElement

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.task import Tasks
from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.task_comment import TaskComment
from todo_api.models.task_list import TaskList
from todo_api.models.teams import Team
from todo_api.services.trash.resource_models import RESOURCE_MODELS


def retention_purge_filter(
    resource_type: TrashResourceType,
    now: int,
) -> ColumnElement[bool]:
    model = RESOURCE_MODELS[resource_type]
    conditions = [
        model.deleted_at.is_not(None),
        model.purge_after <= now,
        model.deletion_batch_id.is_not(None),
    ]

    if resource_type == TrashResourceType.TASK:
        child = aliased(Tasks, name="purge_child")
        conditions.extend([
            ~select(child.id).where(
                child.parent_task_id == Tasks.id,
            ).correlate(Tasks).exists(),
            ~select(TaskComment.id).where(
                TaskComment.task_id == Tasks.id,
            ).correlate(Tasks).exists(),
            ~select(TaskAttachment.id).where(
                TaskAttachment.task_id == Tasks.id,
            ).correlate(Tasks).exists(),
        ])

    elif resource_type == TrashResourceType.LIST:
        conditions.append(
            ~select(Tasks.id).where(
                Tasks.list_id == TaskList.id,
            ).correlate(TaskList).exists()
        )

    elif resource_type == TrashResourceType.TEAM:
        conditions.extend([
            ~select(TaskList.id).where(
                TaskList.team_id == Team.id,
            ).correlate(Team).exists(),
            ~select(Tasks.id).where(
                Tasks.team_id == Team.id,
            ).correlate(Team).exists(),
        ])

    return and_(*conditions)
