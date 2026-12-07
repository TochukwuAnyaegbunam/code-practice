from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.task_status import TaskStatus
from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.schemas.tasks.bulk import (
    BulkResolveResponse,
    BulkResolveTasks,
)
from todo_api.schemas.tasks.task_response import TaskResponse
from todo_api.services.activity import (
    record_task_activity_change,
    snapshot_task_activity,
)
from todo_api.services.notifications.reminder_service import (
    sync_task_reminders,
)
from todo_api.services.notifications.task_event_service import (
    queue_task_change_notifications,
)
from todo_api.services.tasks.exceptions import TaskAssignmentConflictError
from todo_api.services.tasks.require_status_transition import (
    require_status_transition,
)
from todo_api.services.tasks.history.record_task_status_change import (
    record_task_status_change,
)

from .bulk_task_transaction import bulk_task_transaction
from .lock_bulk_selection import lock_bulk_selection

async def bulk_resolve_tasks(
    database: AsyncSession,
    current_user: User,
    task_data: BulkResolveTasks,
) -> BulkResolveResponse:
    async with bulk_task_transaction(database):
        families = await lock_bulk_selection(
            database,
            task_data.task_ids,
            current_user,
            allow_assignee=True,
        )

        selected_tasks = [
            families[task_id][0]
            for task_id in task_data.task_ids
        ]

        target_status = TaskStatus.RESOLVED

        for task in selected_tasks:
            require_status_transition(
                task.Status,
                target_status,
            )

        updated_count = 0

        for task in selected_tasks:
            if task.Status == target_status.value:
                continue

            before = snapshot_task_activity(task)

            result = await database.execute(
                update(Tasks).where(
                    Tasks.id == task.id,
                    Tasks.Status == task.Status,
                    Tasks.schedule_version == task.schedule_version,
                ).values(
                    Status=target_status.value,
                    schedule_version=Tasks.schedule_version + 1,
                ),
                execution_options={"synchronize_session": False},
            )

            if result.rowcount != 1:
                raise TaskAssignmentConflictError()

            await database.refresh(task)

            await record_task_status_change(
                database,
                task,
                current_user.id,
                previous_status=TaskStatus(before["Status"]).value,
            )

            await record_task_activity_change(
                database,
                task,
                current_user.id,
                before,
                action="task.status_changed",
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

            updated_count += 1

        response = BulkResolveResponse(
            items=[
                TaskResponse.model_validate(task)
                for task in selected_tasks
            ],
            updated_count=updated_count,
        )

    return response
