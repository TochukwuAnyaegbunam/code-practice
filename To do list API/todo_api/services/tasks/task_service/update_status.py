from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.schemas.tasks.task_status_update import TaskStatusUpdate
from todo_api.services.notifications.task_event_service import snapshot_task
from todo_api.services.tasks.exceptions import TaskPermissionError
from todo_api.services.tasks.permissions import get_visible_task, task_management_filter, task_visibility_filter
from todo_api.services.tasks.list_helpers import require_task_list_editable, task_list_filter
from todo_api.services.tasks.require_status_transition import require_status_transition

from .execute_task_change import execute_task_change
from .save_task_with_reminders import save_task_with_reminders


async def update_status(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    task_data: TaskStatusUpdate,
) -> Tasks:
    task = await get_visible_task(database, task_id, current_user)

    allowed_task = (
        Tasks.id == task_id,
        task_visibility_filter(current_user),
        or_(
            Tasks.user_id == current_user.id,
            task_management_filter(current_user),
        ),
    )

    permitted_id = await database.scalar(select(Tasks.id).where(*allowed_task))

    if permitted_id is None:
        raise TaskPermissionError()

    await require_task_list_editable(database, task, current_user)

    new_status = task_data.Status
    require_status_transition(task.Status, new_status)

    if task.Status == new_status.value:
        return task

    before = snapshot_task(task)
    actor_id = current_user.id

    statement = (
        update(Tasks)
        .where(
            *allowed_task,
            Tasks.schedule_version == task.schedule_version,
            task_list_filter(current_user,active_only=True,require_editing=True),
            Tasks.Status==task.Status
        )
        .values(
            Status=new_status.value,
            schedule_version=Tasks.schedule_version + 1,
        )
    )

    await execute_task_change(database, statement, conflict_on_failure=True)
    await save_task_with_reminders(database, task, actor_id, before)

    return task
