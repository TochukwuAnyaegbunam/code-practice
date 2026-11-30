from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from tdl.models.task import Tasks
from tdl.models.user import User
from tdl.schemas.tasks.task_move_list import TaskMoveList
from tdl.services.lists.permissions import get_active_list
from tdl.services.notifications.reminder_service import sync_task_reminders
from tdl.services.notifications.task_event_service import (
    queue_task_change_notifications,
    snapshot_task,
)
from tdl.services.tasks.eligible_assignee_query import eligible_assignee_query
from tdl.services.tasks.exceptions import TaskAssignmentConflictError,TaskAssigneeNotEligibleError
from tdl.services.tasks.list_helpers import (
    guard_active_list,
    require_task_list_editable,
    task_list_filter,
    validate_task_list_scope,
)
from tdl.services.tasks.permissions import (
    get_visible_task,
    require_task_manager,
    task_management_filter,
    task_visibility_filter,
)
from tdl.services.transactions import commit_changes


async def move_task_to_list(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    move_data: TaskMoveList,
) -> Tasks:
    task = await get_visible_task(database, task_id, current_user)
    await require_task_manager(database, task_id, current_user)
    await require_task_list_editable(database, task, current_user)

    target_list = None

    if move_data.list_id is not None:
        target_list = await get_active_list(database, move_data.list_id, current_user, require_editing=True)
        validate_task_list_scope(task, target_list)

    if task.list_id == move_data.list_id:
        return task

    before = snapshot_task(task)
    actor_id = current_user.id
    old_version = task.schedule_version

    try:
        if target_list is not None:
            await guard_active_list(database, target_list, current_user)

        eligible_assignee = eligible_assignee_query(
            task.user_id,
            team_id=task.team_id,
            list_id=move_data.list_id,
            personal_owner_id=task.owner_id,
        )

        if await database.scalar(eligible_assignee) is None:
            raise TaskAssigneeNotEligibleError(
                "The current assignee cannot access the destination. "
                "Reassign the task before moving it."
            )

        result = await database.execute(
            update(Tasks).where(
                Tasks.id == task_id,
                Tasks.schedule_version == old_version,
                eligible_assignee.exists(),
                task_visibility_filter(current_user),
                task_management_filter(current_user),
                task_list_filter(current_user,active_only=True,require_editing=True),
            ).values(
                list_id=move_data.list_id,
                schedule_version=Tasks.schedule_version + 1,
            ),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise TaskAssignmentConflictError()

        await database.refresh(task)
        await sync_task_reminders(database, task)
        await queue_task_change_notifications(database, task, actor_id, before)
        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise

    return task