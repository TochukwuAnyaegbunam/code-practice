from sqlalchemy import select, update, or_
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.services.soft_delete.task_is_live import task_is_live
from todo_api.services.tasks.exceptions import (
    TaskAssignmentConflictError,
    TaskHierarchyError,
    TaskNotFoundError,
    TaskPermissionError,
)
from todo_api.services.tasks.list_helpers import (
    require_task_list_editable,
    task_list_filter,
)
from todo_api.services.tasks.permissions import (
    task_management_filter,
    task_visibility_filter,
)

async def lock_task_family(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    *,
    allow_assignee: bool = False,
) -> list[Tasks]:
    task = await database.scalar(
        select(Tasks).where(
            Tasks.id == task_id,
            task_visibility_filter(current_user),
        ).execution_options(populate_existing=True)
    )

    if task is None:
        raise TaskNotFoundError()

    edit_permission=task_management_filter(current_user)

    if allow_assignee:
        edit_permission = or_(
            edit_permission,
            Tasks.user_id == current_user.id,
        )

    permitted_id=await database.scalar(
        select(Tasks.id).where(
            Tasks.id == task_id,
            task_visibility_filter(current_user),
            edit_permission,
        )
    )

    if permitted_id is None:
        raise TaskPermissionError()


    await require_task_list_editable(database, task, current_user)

    active_actor = select(User.id).where(
        User.id == current_user.id,
        User.is_active.is_(True),
        User.email_verified.is_(True),
        User.token_version == current_user.token_version,
    )

    if current_user.is_admin:
        active_actor = active_actor.where(
            User.is_admin.is_(True),
        )

    result = await database.execute(
        update(Tasks).where(
            Tasks.id == task_id,
            Tasks.schedule_version == task.schedule_version,
            task_visibility_filter(current_user),
            edit_permission,
            task_list_filter(
                current_user,
                active_only=True,
                require_editing=True,
            ),
            active_actor.exists(),
        ).values(
            updated_at=Tasks.updated_at,
        ),
        execution_options={"synchronize_session": False},
    )

    if result.rowcount != 1:
        raise TaskAssignmentConflictError()

    await database.refresh(task)

    if task.parent_task_id is not None:
        parent = await database.scalar(
            select(Tasks).where(
                Tasks.id == task.parent_task_id,
                task_is_live(),
            ).execution_options(populate_existing=True)
        )

        if (
            parent is None
            or parent.parent_task_id is not None
            or parent.list_id != task.list_id
            or parent.team_id != task.team_id
        ):
            raise TaskHierarchyError(
                "The subtask must belong to its parent's list and team."
            )

        return [task]

    children = list(
        (
            await database.scalars(
                select(Tasks).where(
                    Tasks.parent_task_id == task.id,
                    task_is_live(),
                ).order_by(
                    Tasks.id,
                ).execution_options(populate_existing=True)
            )
        ).all()
    )

    for child in children:
        if (
            child.list_id != task.list_id
            or child.team_id != task.team_id
        ):
            raise TaskHierarchyError(
                "Subtasks must belong to their parent's list and team."
            )

    return [task, *children]
