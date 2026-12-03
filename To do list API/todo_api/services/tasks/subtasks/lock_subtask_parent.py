from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.services.tasks.exceptions import (
    TaskAssignmentConflictError,
    TaskHierarchyError,
    TaskNotFoundError,
)
from todo_api.services.tasks.list_helpers import (
    require_task_list_editable,
    task_list_filter,
)
from todo_api.services.tasks.permissions import (
    require_task_manager,
    task_management_filter,
    task_visibility_filter,
)

async def lock_subtask_parent(
    database: AsyncSession,
    parent_task_id: int,
    current_user: User,
) -> Tasks:
    parent = await database.scalar(
        select(Tasks).where(
            Tasks.id == parent_task_id,
            task_visibility_filter(current_user),
        ).execution_options(populate_existing=True)
    )

    if parent is None:
        raise TaskNotFoundError()

    if parent.parent_task_id is not None:
        raise TaskHierarchyError()

    await require_task_manager(
        database,
        parent_task_id,
        current_user,
    )

    await require_task_list_editable(
        database,
        parent,
        current_user,
    )

    active_actor = select(User.id).where(
        User.id == current_user.id,
        User.is_active.is_(True),
        User.email_verified.is_(True),
        User.token_version == current_user.token_version,
    )

    if current_user.is_admin:
        active_actor = active_actor.where(User.is_admin.is_(True))

    result = await database.execute(
        update(Tasks).where(
            Tasks.id == parent_task_id,
            Tasks.parent_task_id.is_(None),
            Tasks.schedule_version == parent.schedule_version,
            task_visibility_filter(current_user),
            task_management_filter(current_user),
            task_list_filter(
                current_user,
                active_only=True,
                require_editing=True,
            ),
            active_actor.exists(),
        ).values(updated_at=Tasks.updated_at),
        execution_options={"synchronize_session": False},
    )

    if result.rowcount != 1:
        raise TaskAssignmentConflictError(
            "The parent task or your permissions changed. "
            "Refresh and retry."
        )

    await database.refresh(parent)
    return parent