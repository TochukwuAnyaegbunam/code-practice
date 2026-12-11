from sqlalchemy import and_, select
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.task import Tasks
from todo_api.models.task_comment import TaskComment

from .task_is_live import task_is_live


def comment_is_live() -> ColumnElement[bool]:
    live_task = (
        select(Tasks.id).where(
            Tasks.id == TaskComment.task_id,
            task_is_live(),
        ).correlate(TaskComment).exists()
    )

    return and_(
        TaskComment.deleted_at.is_(None),
        live_task,
    )