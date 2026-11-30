from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.schemas.tasks.task_update import TaskUpdate
from todo_api.services.notifications.task_event_service import snapshot_task
from todo_api.services.tasks.permissions import get_visible_task, require_task_manager, task_management_filter, task_visibility_filter
from todo_api.services.tasks.list_helpers import require_task_list_editable, task_list_filter
from todo_api.services.tasks.require_status_transition import require_status_transition

from .execute_task_change import execute_task_change
from .get_schedule_values import get_schedule_values
from .save_task_with_reminders import save_task_with_reminders


async def update_task(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    task_data: TaskUpdate,
) -> Tasks:
    task = await get_visible_task(database, task_id, current_user)
    await require_task_manager(database, task_id, current_user)
    await require_task_list_editable(
        database,
        task,
        current_user,
    )

    schedule_values = get_schedule_values(task_data, task)
    require_status_transition(task.Status,task_data.Status)
    values = {
        "Name": task_data.Name,
        "Description": task_data.Description,
        "Status": task_data.Status.value,
        **schedule_values,
    }

    if "priority" in task_data.model_fields_set:
        values["priority"] = task_data.priority.value

    if all(getattr(task, field) == value for field, value in values.items()):
        return task

    before = snapshot_task(task)
    actor_id = current_user.id

    statement = (
        update(Tasks).where(
            Tasks.id == task_id,
            Tasks.schedule_version == task.schedule_version,
            Tasks.Status==task.Status,
            task_visibility_filter(current_user),
            task_management_filter(current_user),
            task_list_filter(current_user,active_only=True,require_editing=True),
        ).values(
            **values,
            schedule_version=Tasks.schedule_version + 1,
        )
    )

    await execute_task_change(database, statement, conflict_on_failure=True)
    await save_task_with_reminders(database, task, actor_id, before)

    return task