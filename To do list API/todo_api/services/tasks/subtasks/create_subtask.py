from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.schemas.tasks import SubtaskCreate
from todo_api.services.notifications.reminder_service import (
    sync_task_reminders,
)
from todo_api.services.notifications.task_event_service import (
    queue_assignment_notification,
)
from todo_api.services.tasks.eligible_assignee_query import (
    eligible_assignee_query,
)
from todo_api.services.tasks.exceptions import TaskAssigneeNotEligibleError
from todo_api.services.tasks.task_service.get_schedule_values import (
    get_schedule_values,
)
from todo_api.services.transactions import commit_changes
from todo_api.services.tasks.ordering.get_next_task_position import (
    get_next_task_position,
)
from todo_api.services.tasks.history.record_task_status_change import (
    record_task_status_change,
)
from todo_api.services.activity import record_activity

from .lock_subtask_parent import lock_subtask_parent

async def create_subtask(
    database: AsyncSession,
    parent_task_id: int,
    current_user: User,
    subtask_data: SubtaskCreate,
) -> Tasks:
    try:
        parent = await lock_subtask_parent(
            database,
            parent_task_id,
            current_user,
        )

        assignee_id = (
            subtask_data.assignee_id
            if subtask_data.assignee_id is not None
            else parent.user_id
        )

        eligible_assignee = eligible_assignee_query(
            assignee_id,
            team_id=parent.team_id,
            list_id=parent.list_id,
            personal_owner_id=parent.owner_id,
        )

        if await database.scalar(eligible_assignee) is None:
            raise TaskAssigneeNotEligibleError()

        position= await get_next_task_position(
            database,
            list_id=parent.list_id,
            parent_task_id=parent.id,
        )

        schedule_values = get_schedule_values(subtask_data)

        subtask = Tasks(
            Name=subtask_data.Name,
            Description=subtask_data.Description,
            priority=subtask_data.priority.value,
            parent_task_id=parent.id,
            creator_id=current_user.id,
            owner_id=parent.owner_id,
            user_id=assignee_id,
            team_id=parent.team_id,
            list_id=parent.list_id,
            **schedule_values,
        )

        database.add(subtask)

        await database.flush()

        await record_task_status_change(
            database,
            subtask,
            current_user.id,
            previous_status=None,
        )

        await record_activity(
            database,
            action="task.created",
            actor_id=current_user.id,
            list_id=subtask.list_id,
            task_id=subtask.id,
            data={
                "name": subtask.Name,
                "status": subtask.Status,
                "priority": subtask.priority,
                "assignee_id": subtask.user_id,
                "parent_task_id": parent.id,
            }
        )


        await sync_task_reminders(database, subtask)

        await queue_assignment_notification(
            database,
            subtask,
            current_user.id,
            ["user_id"],
        )

        await database.refresh(subtask)
        await commit_changes(database)

        return subtask

    except BaseException:
        await database.rollback()
        raise