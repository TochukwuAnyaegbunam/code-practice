from todo_api.services.tasks.list_helpers import (
    require_task_list_editable,
    task_list_filter,
)
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.user import User
from todo_api.schemas.tasks.task_ownership_transfer import TaskOwnershipTransfer
from todo_api.services.audit import record_audit
from todo_api.services.activity import (
    record_task_activity_change,
    snapshot_task_activity,
)
from todo_api.services.notifications.reminder_service import sync_task_reminders
from todo_api.services.notifications.task_event_service import (
    queue_task_change_notifications,
)
from todo_api.services.tasks.exceptions import (
    TaskOwnershipConflictError,
    TaskOwnershipTransferError,
)
from todo_api.services.tasks.permissions import (
    get_visible_task,
    require_task_manager,
    task_management_filter,
    task_visibility_filter,
)
from todo_api.services.teams.permissions import eligible_team_member_query
from todo_api.services.transactions import commit_changes


async def transfer_task_ownership(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    transfer_data: TaskOwnershipTransfer,
) -> Tasks:
    task = await get_visible_task(database, task_id, current_user)
    await require_task_manager(database, task_id, current_user)
    await require_task_list_editable(database, task, current_user)

    if task.team_id is None:
        raise TaskOwnershipTransferError(
            "Ownership transfer is available only for team tasks"
        )

    team_id = task.team_id
    old_owner_id = task.owner_id
    old_version = task.schedule_version
    new_owner_id = transfer_data.new_owner_id
    actor_id = current_user.id
    before = snapshot_task_activity(task)
    eligible_owner = eligible_team_member_query(team_id, new_owner_id)

    if await database.scalar(eligible_owner) is None:
        raise TaskOwnershipTransferError()

    if old_owner_id == new_owner_id:
        return task

    statement = (
        update(Tasks)
        .where(
            Tasks.id == task_id,
            Tasks.team_id == team_id,
            Tasks.owner_id == old_owner_id,
            Tasks.schedule_version == old_version,
            task_visibility_filter(current_user),
            task_management_filter(current_user),
            task_list_filter(current_user,active_only=True,require_editing=True),
            eligible_owner.exists(),
        )
        .values(
            owner_id=new_owner_id,
            schedule_version=Tasks.schedule_version + 1,
        )
    )

    try:
        result = await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise TaskOwnershipConflictError()

        await database.refresh(task)
        await record_audit(
            database,
            action="task.ownership_transferred",
            target_type="task",
            target_id=task_id,
            actor_id=actor_id,
            list_id=task.list_id,
            team_id=task.team_id,
            data={
                "before": {"owner_id": old_owner_id},
                "after": {"owner_id": new_owner_id},
            },
        )
        await record_task_activity_change(
            database,
            task,
            actor_id,
            before,
            action="task.ownership_transferred",
        )
        await sync_task_reminders(database, task)
        await queue_task_change_notifications(database, task, actor_id, before)
        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise

    return task
