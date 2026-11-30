from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.services.tasks.list_helpers import (
    require_task_list_editable,
    task_list_filter,
)
from todo_api.services.tasks.permissions import (
    get_visible_task,
    require_task_manager,
    task_management_filter,
    task_visibility_filter,
)

from .exceptions import AttachmentConflictError

async def lock_attachment_task(
    database: AsyncSession,
    task_id: int,
    current_user: User,
) -> None:
    task = await get_visible_task(database, task_id, current_user)
    await database.refresh(task)
    await require_task_manager(database, task_id, current_user)
    await require_task_list_editable(database, task, current_user)

    active_actor = select(User.id).where(
        User.id == current_user.id,
        User.is_active.is_(True),
        User.email_verified.is_(True),
        User.token_version == current_user.token_version,
    )

    if current_user.is_admin:
        active_actor = active_actor.where(User.is_admin.is_(True))

    statement = (
        update(Tasks).where(
            Tasks.id == task_id,
            Tasks.schedule_version == task.schedule_version,
            task_visibility_filter(current_user),
            task_management_filter(current_user),
            task_list_filter(
                current_user,
                active_only=True,
                require_editing=True,
            ),
            active_actor.exists(),
        ).values(updated_at=Tasks.updated_at)
    )

    result = await database.execute(
        statement,
        execution_options={"synchronize_session": False},
    )

    if result.rowcount != 1:
        raise AttachmentConflictError()