from sqlalchemy import select
from sqlalchemy.sql import Select

from todo_api.models.task import Tasks
from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.user import User
from todo_api.services.tasks.permissions import task_visibility_filter
from todo_api.services.soft_delete.attachment_is_live import attachment_is_live


def visible_attachment_query(task_id: int, current_user: User) -> Select:
    active_actor = select(User.id).where(
        User.id == current_user.id,
        User.is_active.is_(True),
        User.email_verified.is_(True),
        User.token_version == current_user.token_version,
    )

    if current_user.is_admin:
        active_actor = active_actor.where(User.is_admin.is_(True))

    return (
        select(TaskAttachment)
        .join(Tasks, Tasks.id == TaskAttachment.task_id)
        .where(
            Tasks.id == task_id,
            task_visibility_filter(current_user),
            attachment_is_live(),
            active_actor.exists(),
        )
        .execution_options(populate_existing=True)
    )
