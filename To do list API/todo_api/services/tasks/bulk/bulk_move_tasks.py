from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.schemas.tasks.bulk import (
    BulkMoveResponse,
    BulkMoveTasks,
)
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.services.activity import (
    record_task_activity_change,
    snapshot_task_activity,
)
from todo_api.services.lists.permissions import get_active_list
from todo_api.services.notifications.reminder_service import (
    sync_task_reminders,
)
from todo_api.services.notifications.task_event_service import (
    queue_task_change_notifications,
)
from todo_api.services.tasks.eligible_assignee_query import (
    eligible_assignee_query,
)
from todo_api.services.tasks.exceptions import (
    TaskAssigneeNotEligibleError,
    TaskAssignmentConflictError,
    TaskHierarchyError,
)
from todo_api.services.tasks.list_helpers import (
    guard_active_list,
    validate_task_list_scope,
)
from todo_api.services.tasks.ordering.get_next_task_position import (
    get_next_task_position,
)

from .bulk_task_transaction import bulk_task_transaction
from .lock_bulk_selection import lock_bulk_selection


async def bulk_move_tasks(
    database: AsyncSession,
    current_user: User,
    task_data: BulkMoveTasks,
) -> BulkMoveResponse:
    async with bulk_task_transaction(database):
        families = await lock_bulk_selection(
            database,
            task_data.task_ids,
            current_user,
            allow_assignee=False,
        )

        for family in families.values():
            if family[0].parent_task_id is not None:
                raise TaskHierarchyError(
                    "Select parent tasks when moving between lists. "
                    "Subtasks move with their parent."
                )

        target_list = await get_active_list(
            database,
            task_data.list_id,
            current_user,
            require_editing=True,
        )

        await guard_active_list(
            database,
            target_list,
            current_user,
        )

        moving_families = [
            family
            for family in families.values()
            if family[0].list_id != target_list.id
        ]

        for family in moving_families:
            for task in family:
                validate_task_list_scope(task, target_list)

                eligible_assignee = eligible_assignee_query(
                    task.user_id,
                    team_id=task.team_id,
                    list_id=target_list.id,
                    personal_owner_id=task.owner_id,
                )

                if await database.scalar(eligible_assignee) is None:
                    raise TaskAssigneeNotEligibleError(
                        f"The assignee of task {task.id} cannot access "
                        "the destination. Reassign it before moving."
                    )

        next_position = await get_next_task_position(
            database,
            list_id=target_list.id,
        )

        moved_count = 0

        for family in moving_families:
            parent = family[0]

            for task in family:
                before = snapshot_task_activity(task)

                previous_list = (
                    Tasks.list_id.is_(None)
                    if task.list_id is None
                    else Tasks.list_id == task.list_id
                )

                result = await database.execute(
                    update(Tasks).where(
                        Tasks.id == task.id,
                        Tasks.schedule_version == task.schedule_version,
                        previous_list,
                    ).values(
                        list_id=target_list.id,
                        position=(
                            next_position
                            if task.id == parent.id
                            else task.position
                        ),
                        schedule_version=Tasks.schedule_version + 1,
                    ),
                    execution_options={"synchronize_session": False},
                )

                if result.rowcount != 1:
                    raise TaskAssignmentConflictError()

                await database.refresh(task)

                await record_task_activity_change(
                    database,
                    task,
                    current_user.id,
                    before,
                    action="task.moved",
                )

                await sync_task_reminders(
                    database,
                    task,
                )

                await queue_task_change_notifications(
                    database,
                    task,
                    current_user.id,
                    before,
                )

                moved_count += 1

            next_position += 1

        response = BulkMoveResponse(
            items=[
                TaskResponse.model_validate(task)
                for family in families.values()
                for task in family
            ],
            moved_count=moved_count,
        )

    return response
