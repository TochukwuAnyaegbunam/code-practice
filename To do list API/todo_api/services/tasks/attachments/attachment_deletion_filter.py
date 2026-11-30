from sqlalchemy import and_, or_, select, true
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.task import Tasks
from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.services.lists.permissions import list_management_filter
from todo_api.services.tasks.permissions import task_management_filter


def attachment_deletion_filter(current_user: User) -> ColumnElement[bool]:
    if current_user.is_admin:
        return true()

    owned_list = (
        select(TaskList.id)
        .where(
            TaskList.id == Tasks.list_id,
            list_management_filter(current_user),
        )
        .correlate(Tasks)
        .exists()
    )

    return or_(
        TaskAttachment.uploader_id == current_user.id,
        and_(Tasks.list_id.is_not(None), owned_list),
        and_(Tasks.list_id.is_(None), task_management_filter(current_user)),
    )
