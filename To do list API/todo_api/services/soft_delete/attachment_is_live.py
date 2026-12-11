from sqlalchemy import and_, select
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.task import Tasks
from todo_api.models.task_attachment import TaskAttachment

from .task_is_live import task_is_live


def attachment_is_live() -> ColumnElement[bool]:
    live_task = (
        select(Tasks.id).where(
            Tasks.id == TaskAttachment.task_id,
            task_is_live(),
        ).correlate(TaskAttachment).exists()
    )

    return and_(
        TaskAttachment.deleted_at.is_(None),
        live_task,
    )