from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.schemas.tasks.task_creation import TaskCreate
from todo_api.services.notifications.reminder_service import sync_task_reminders
from todo_api.services.transactions import commit_changes
from todo_api.services.lists.permissions import get_active_list
from todo_api.services.tasks.list_helpers import guard_active_list, validate_task_list_scope
from todo_api.services.tasks.eligible_assignee_query import eligible_assignee_query
from todo_api.services.tasks.exceptions import TaskAssigneeNotEligibleError
from todo_api.services.tasks.ordering.get_next_task_position import (
    get_next_task_position,
)
from todo_api.services.tasks.history.record_task_status_change import (
    record_task_status_change,
)
from todo_api.services.activity import record_activity

from .get_schedule_values import get_schedule_values

async def create_task(
    database: AsyncSession,
    current_user: User,
    task_data: TaskCreate,
) -> Tasks:
    schedule_values = get_schedule_values(task_data)

    task_list = None

    if task_data.list_id is not None:
        task_list = await get_active_list(
            database,
            task_data.list_id,
            current_user,
            require_editing=True,
        )

    task = Tasks(
        Name=task_data.Name,
        Description=task_data.Description,
        priority=task_data.priority.value,
        creator_id=current_user.id,
        owner_id=(
            task_list.owner_id
            if task_list is not None and task_list.team_id is None
            else current_user.id
        ),
        user_id=current_user.id,
        team_id=task_list.team_id if task_list is not None else None,
        list_id=task_list.id if task_list is not None else None,
        **schedule_values,
    )

    if task_list is not None:
        validate_task_list_scope(task, task_list)

    try:
        if task_list is not None:
            await guard_active_list(
                database,
                task_list,
                current_user,
                require_membership=True,
            )

        eligible_assignee = eligible_assignee_query(
            task.user_id,
            team_id=task.team_id,
            list_id=task.list_id,
            personal_owner_id=task.owner_id,
        )

        if await database.scalar(eligible_assignee) is None:
            raise TaskAssigneeNotEligibleError()

        

        task.position = await get_next_task_position(
            database,
            list_id=task.list_id,
)
        database.add(task)

        await database.flush()

        await record_task_status_change(
            database,
            task,
            current_user.id,
            previous_status=None,
        )

        await record_activity(
            database,
            action="task.created",
            actor_id=current_user.id,
            list_id=task.list_id,
            task_id=task.id,
            data={
                "name":task.Name,
                "status":task.Status,
                "priority":task.priority,
                "assignee_id":task.user_id,
            }
        )

        await sync_task_reminders(database, task)

        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise

    await database.refresh(task)
    return task