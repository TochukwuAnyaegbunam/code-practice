from sqlalchemy import and_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.invitation import Invitation
from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.services.invitations.cancel_invitation_deliveries import (
    cancel_invitation_deliveries,
)
from todo_api.services.soft_delete.get_soft_delete_values import get_soft_delete_values
from todo_api.services.soft_delete.record_soft_deletion import record_soft_deletion
from todo_api.services.soft_delete.soft_delete_tasks import soft_delete_tasks
from todo_api.services.soft_delete.team_is_live import team_is_live
from todo_api.services.teams.exceptions import TeamOwnershipConflictError
from todo_api.services.teams.permissions import get_accessible_team
from todo_api.services.transactions import commit_changes


async def delete_team(
    database: AsyncSession,
    team_id: int,
    current_user: User,
) -> None:
    try:
        team = await get_accessible_team(
            database, team_id, current_user, require_owner=True,
        )
        values = get_soft_delete_values(current_user.id)

        actor = select(User.id).where(
            User.id == current_user.id,
            User.is_active.is_(True),
            User.email_verified.is_(True),
            User.token_version == current_user.token_version,
        )

        conditions = [
            Team.id == team_id,
            Team.creator_id == team.creator_id,
            team_is_live(),
        ]

        if current_user.is_admin:
            actor = actor.where(User.is_admin.is_(True))
        else:
            membership = select(TeamMembers.user_id).where(
                TeamMembers.team_id == team_id,
                TeamMembers.user_id == current_user.id,
            ).exists()
            conditions.extend([
                Team.creator_id == current_user.id,
                membership,
            ])

        changed_id = await database.scalar(
            update(Team)
            .where(*conditions, actor.exists())
            .values(**values)
            .returning(Team.id),
            execution_options={"synchronize_session": False},
        )

        if changed_id is None:
            raise TeamOwnershipConflictError()

        lists = await database.execute(
            update(TaskList)
            .where(
                TaskList.team_id == team_id,
                TaskList.deleted_at.is_(None),
            )
            .values(
                **values,
                version=TaskList.version + 1,
                updated_at=values["deleted_at"],
            )
            .returning(TaskList.id, TaskList.owner_id),
            execution_options={"synchronize_session": False},
        )
        changed_lists = lists.all()
        new_list_ids = select(TaskList.id).where(
            TaskList.team_id == team_id,
            TaskList.deletion_batch_id == values["deletion_batch_id"],
        )

        await soft_delete_tasks(
            database,
            task_ids=select(Tasks.id).where(
                or_(
                    and_(Tasks.team_id == team_id, Tasks.list_id.is_(None)),
                    Tasks.list_id.in_(new_list_ids),
                )
            ),
            values=values,
            actor_id=current_user.id,
            reason="team_deleted",
        )

        team_list_ids = select(TaskList.id).where(TaskList.team_id == team_id)
        await cancel_invitation_deliveries(
            database,
            select(Invitation.id).where(
                or_(
                    Invitation.team_id == team_id,
                    Invitation.list_id.in_(team_list_ids),
                )
            ),
        )

        for list_id, owner_id in changed_lists:
            await record_soft_deletion(
                database,
                target_type="list",
                target_id=list_id,
                actor_id=current_user.id,
                values=values,
                reason="team_deleted",
                list_id=list_id,
                team_id=team_id,
                data={"owner_id": owner_id},
            )

        await record_soft_deletion(
            database,
            target_type="team",
            target_id=team_id,
            actor_id=current_user.id,
            values=values,
            reason="team_deleted",
            team_id=team_id,
            data={"owner_id": team.creator_id},
        )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
