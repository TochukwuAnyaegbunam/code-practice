from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.schemas.tasks.task_move_list import TaskMoveList
from todo_api.services.activity import (
    record_task_activity_change,
    snapshot_task_activity,
)
from todo_api.services.lists.permissions import get_active_list
from todo_api.services.notifications.reminder_service import sync_task_reminders
from todo_api.services.notifications.task_event_service import (
    queue_task_change_notifications,
)
from todo_api.services.tasks.eligible_assignee_query import eligible_assignee_query
from todo_api.services.tasks.exceptions import (
    TaskAssigneeNotEligibleError,
    TaskAssignmentConflictError,
    TaskHierarchyError,
)
from todo_api.services.tasks.list_helpers import (
    guard_active_list,
    validate_task_list_scope,
)
from todo_api.services.tasks.subtasks.lock_task_family import lock_task_family
from todo_api.services.transactions import commit_changes
from todo_api.services.tasks.ordering.get_next_task_position import (
    get_next_task_position,
)

async def move_task_to_list(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    move_data: TaskMoveList,
) -> Tasks:
    try:
        family = await lock_task_family(
            database,
            task_id,
            current_user,
        )
        task = family[0]

        if task.list_id == move_data.list_id:
            await commit_changes(database)
            return task

        if task.parent_task_id is not None:
            raise TaskHierarchyError(
                "Move the parent task to move this subtask."
            )

        target_list = None

        if move_data.list_id is not None:
            target_list = await get_active_list(
                database,
                move_data.list_id,
                current_user,
                require_editing=True,
            )

            for member in family:
                validate_task_list_scope(member, target_list)

            await guard_active_list(
                database,
                target_list,
                current_user,
            )

        for member in family:
            eligible_assignee = eligible_assignee_query(
                member.user_id,
                team_id=member.team_id,
                list_id=move_data.list_id,
                personal_owner_id=member.owner_id,
            )

            if await database.scalar(eligible_assignee) is None:
                raise TaskAssigneeNotEligibleError(
                    f"The assignee of task {member.id} cannot access "
                    "the destination. Reassign it before moving."
                )

        destination_position = await get_next_task_position(
            database,
            list_id=move_data.list_id,
)
            
        for member in family:
            before = snapshot_task_activity(member)

            result = await database.execute(
                update(Tasks).where(
                    Tasks.id == member.id,
                    Tasks.schedule_version == member.schedule_version,
                ).values(
                    list_id=move_data.list_id,
                    position=(
                        destination_position
                        if member.id == task.id
                        else member.position
                    ),
                    schedule_version=Tasks.schedule_version + 1,
                ),
                execution_options={"synchronize_session": False},
            )

            if result.rowcount != 1:
                raise TaskAssignmentConflictError()

            await database.refresh(member)

            await record_task_activity_change(
                database,
                member,
                current_user.id,
                before,
                action="task.moved",
            )

            await sync_task_reminders(database, member)

            await queue_task_change_notifications(
                database,
                member,
                current_user.id,
                before,
            )

        await commit_changes(database)
        return task

    except BaseException:
        await database.rollback()
        raise
