from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.schemas.tasks.task_assignment import TaskAssignment
from todo_api.services.soft_delete.task_is_live import task_is_live
from todo_api.services.soft_delete.team_is_live import team_is_live
from todo_api.services.activity import (
    record_task_activity_change,
    snapshot_task_activity,
)
from todo_api.services.notifications.reminder_service import sync_task_reminders
from todo_api.services.notifications.task_event_service import (
    queue_assignment_notification,
)
from todo_api.services.tasks.eligible_assignee_query import eligible_assignee_query
from todo_api.services.tasks.exceptions import (
    TaskAssigneeNotEligibleError,
    TaskAssignmentConflictError,
    TaskHierarchyError,
)
from todo_api.services.tasks.subtasks.lock_task_family import lock_task_family
from todo_api.services.teams.exceptions import TeamNotFoundError
from todo_api.services.transactions import commit_changes
from todo_api.services.tasks.labels.remove_out_of_scope_labels import (
    remove_out_of_scope_labels,
)

async def assign_task(
    database: AsyncSession,
    task_id: int,
    current_user: User,
    assignment: TaskAssignment,
) -> Tasks:
    try:
        family = await lock_task_family(
            database,
            task_id,
            current_user,
        )
        task = family[0]

        if task.list_id is not None:
            if (
                assignment.team_id is not None
                and assignment.team_id != task.team_id
            ):
                raise TaskAssignmentConflictError(
                    "Assignment cannot change the team of a listed task."
                )

            target_team_id = task.team_id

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

        team_changed = target_team_id != task.team_id

        if task.parent_task_id is not None and team_changed:
            raise TaskHierarchyError(
                "A subtask cannot change teams independently. "
                "Assign its parent to the team first."
            )

        if target_team_id is not None:
            team_id = await database.scalar(
                select(Team.id).where(
                    Team.id == target_team_id,
                    team_is_live(),
                )
            )

            if team_id is None:
                raise TeamNotFoundError()

            if not current_user.is_admin:
                membership = await database.scalar(
                    select(TeamMembers.user_id).where(
                        TeamMembers.team_id == target_team_id,
                        TeamMembers.user_id == current_user.id,
                    )
                )

                if membership is None:
                    raise TeamNotFoundError()

        affected_tasks = family if team_changed else [task]

        for member in affected_tasks:
            assignee_id = (
                assignment.assignee_id
                if member.id == task.id
                else member.user_id
            )

            recipient = eligible_assignee_query(
                assignee_id,
                team_id=target_team_id,
                list_id=member.list_id,
                personal_owner_id=member.owner_id,
            )

            if await database.scalar(recipient) is None:
                raise TaskAssigneeNotEligibleError(
                    f"The proposed assignee of task {member.id} "
                    "cannot access its list or team."
                )

        if (
            not team_changed
            and task.user_id == assignment.assignee_id
        ):
            await commit_changes(database)
            return task

        for member in affected_tasks:
            before = snapshot_task_activity(member)
            old_assignee_id = member.user_id
            old_team_id = member.team_id

            assignee_id = (
                assignment.assignee_id
                if member.id == task.id
                else member.user_id
            )

            result = await database.execute(
                update(Tasks).where(
                    Tasks.id == member.id,
                    Tasks.schedule_version == member.schedule_version,
                    task_is_live(),
                ).values(
                    team_id=target_team_id,
                    user_id=assignee_id,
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
                action="task.assignment_changed",
            )

            if member.team_id !=old_team_id:
                await remove_out_of_scope_labels(
                    database,
                    member,
                )

            await sync_task_reminders(database, member)

            changed_fields = []

            if member.user_id != old_assignee_id:
                changed_fields.append("user_id")

            if member.team_id != old_team_id:
                changed_fields.append("team_id")

            await queue_assignment_notification(
                database,
                member,
                current_user.id,
                changed_fields,
            )

        await commit_changes(database)
        return task

    except BaseException:
        await database.rollback()
        raise
