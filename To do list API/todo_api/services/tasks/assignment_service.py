from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.schemas.tasks.task_assignment import TaskAssignment
from todo_api.services.lists.permissions import get_active_list
from todo_api.services.notifications.reminder_service import sync_task_reminders
from todo_api.services.notifications.task_event_service import queue_assignment_notification
from todo_api.services.tasks.eligible_assignee_query import eligible_assignee_query
from todo_api.services.tasks.exceptions import (
    TaskAssigneeNotEligibleError,
    TaskAssignmentConflictError,
)
from todo_api.services.tasks.list_helpers import (
    task_list_filter,
    validate_task_list_scope,
)
from todo_api.services.tasks.permissions import (
    get_visible_task,
    require_task_manager,
    task_management_filter,
    task_visibility_filter,
)
from todo_api.services.teams.exceptions import TeamNotFoundError
from todo_api.services.transactions import commit_changes

async def assign_task(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    assignment: TaskAssignment,
) -> Tasks:
    task = await get_visible_task(
        database,
        task_id,
        current_user,
    )

    await require_task_manager(database, task_id, current_user)

    if task.list_id is not None:
        task_list = await get_active_list(
            database,
            task.list_id,
            current_user,
            require_editing=True,
        )

        validate_task_list_scope(task, task_list)

        if (
            assignment.team_id is not None
            and assignment.team_id != task_list.team_id
        ):
            raise TaskAssignmentConflictError(
                "Assignment cannot change the team of a listed task."
            )

        target_team_id = task_list.team_id

    elif task.team_id is not None:
        if (
            assignment.team_id is not None
            and assignment.team_id != task.team_id
        ):
            raise TaskAssignmentConflictError(
                "This task already belongs to a different team."
            )

        target_team_id = task.team_id

    else:
        target_team_id = assignment.team_id

    actor_is_member = None

    if target_team_id is not None:
        team = await database.get(Team, target_team_id)

        if team is None:
            raise TeamNotFoundError()

        if not current_user.is_admin:
            actor_is_member = select(TeamMembers.user_id).where(
                TeamMembers.team_id == target_team_id,
                TeamMembers.user_id == current_user.id,
            ).exists()

            if not await database.scalar(select(actor_is_member)):
                raise TeamNotFoundError()

    recipient = eligible_assignee_query(
        assignment.assignee_id,
        team_id=target_team_id,
        list_id=task.list_id,
        personal_owner_id=task.owner_id,
    )

    if await database.scalar(recipient) is None:
        raise TaskAssigneeNotEligibleError()

    if (
        task.team_id == target_team_id
        and task.user_id == assignment.assignee_id
    ):
        return task

    old_assignee_id = task.user_id
    old_team_id = task.team_id
    old_list_id = task.list_id
    old_version = task.schedule_version
    actor_id = current_user.id

    previous_team = (
        Tasks.team_id.is_(None)
        if old_team_id is None
        else Tasks.team_id == old_team_id
    )

    previous_list = (
        Tasks.list_id.is_(None)
        if old_list_id is None
        else Tasks.list_id == old_list_id
    )

    statement = (
        update(Tasks).where(
            Tasks.id == task_id,
            Tasks.user_id == old_assignee_id,
            Tasks.schedule_version == old_version,
            previous_team,
            previous_list,
            task_visibility_filter(current_user),
            task_management_filter(current_user),
            task_list_filter(
                current_user,
                active_only=True,
                require_editing=True,
            ),
            recipient.exists(),
        ).values(
            team_id=target_team_id,
            user_id=assignment.assignee_id,
            schedule_version=Tasks.schedule_version + 1,
        )
    )

    if actor_is_member is not None:
        statement = statement.where(actor_is_member)

    try:
        result = await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise TaskAssignmentConflictError()

        await database.refresh(task)
        await sync_task_reminders(database, task)

        changed_fields = []

        if task.user_id != old_assignee_id:
            changed_fields.append("user_id")

        if task.team_id != old_team_id:
            changed_fields.append("team_id")

        await queue_assignment_notification(
            database,
            task,
            actor_id,
            changed_fields,
        )

        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise

    return task