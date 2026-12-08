from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.label import Label
from todo_api.models.task_list import TaskList
from todo_api.models.task_list_member import TaskListMember
from todo_api.models.team_members import TeamMembers

from .record_audit import record_audit
from .record_task_deletions import record_task_deletions


async def record_account_deletions(
    database: AsyncSession,
    *,
    user_id: int,
    email: str,
    task_ids: Select,
    has_avatar: bool,
) -> None:
    await record_task_deletions(
        database,
        task_ids=task_ids,
        actor_id=user_id,
        reason="account_deleted",
        deleted_user_id=user_id,
    )

    owned_lists = select(TaskList.id).where(TaskList.owner_id == user_id)
    lists = await database.execute(
        select(TaskList.id, TaskList.team_id).where(
            TaskList.owner_id == user_id,
            TaskList.team_id.is_(None),
        )
    )

    for list_id, team_id in lists.all():
        await record_audit(
            database,
            action="list.deleted",
            target_type="list",
            target_id=list_id,
            actor_id=user_id,
            list_id=list_id,
            team_id=team_id,
            data={"reason": "account_deleted"},
        )

    labels = await database.execute(
        select(Label.id, Label.team_id).where(Label.owner_id == user_id)
    )

    for label_id, team_id in labels.all():
        await record_audit(
            database,
            action="label.deleted",
            target_type="label",
            target_id=label_id,
            actor_id=user_id,
            team_id=team_id,
            data={"reason": "account_deleted"},
        )

    memberships = await database.execute(
        select(TaskListMember.list_id, TaskListMember.role, TaskList.team_id)
        .join(TaskList, TaskList.id == TaskListMember.list_id)
        .where(TaskListMember.user_id == user_id)
    )

    for list_id, previous_role, team_id in memberships.all():
        await record_audit(
            database,
            action="list.member_removed",
            target_type="user",
            target_id=user_id,
            actor_id=user_id,
            list_id=list_id,
            team_id=team_id,
            data={
                "reason": "account_deleted",
                "previous_explicit_role": previous_role,
                "explicit_role": None,
            },
        )

    team_ids = await database.scalars(
        select(TeamMembers.team_id).where(TeamMembers.user_id == user_id)
    )

    for team_id in team_ids.all():
        await record_audit(
            database,
            action="team.member_removed",
            target_type="user",
            target_id=user_id,
            actor_id=user_id,
            team_id=team_id,
            data={"reason": "account_deleted"},
        )

    invitation_deletion = or_(
        Invitation.recipient_id == user_id,
        Invitation.recipient_email == email.strip().lower(),
        Invitation.list_id.in_(owned_lists),
    )
    invitations = await database.execute(
        select(
            Invitation.id,
            Invitation.list_id,
            Invitation.team_id,
            Invitation.status,
            invitation_deletion.label("will_delete"),
        ).where(
            or_(
                invitation_deletion,
                and_(
                    Invitation.invited_by_id == user_id,
                    Invitation.status.in_([
                        InvitationStatus.PENDING.value,
                        InvitationStatus.EXPIRED.value,
                    ]),
                ),
            )
        )
    )

    for row in invitations.all():
        invitation_id, list_id, team_id, previous_status, will_delete = row
        await record_audit(
            database,
            action="invitation.deleted" if will_delete else "invitation.revoked",
            target_type="invitation",
            target_id=invitation_id,
            actor_id=user_id,
            list_id=list_id,
            team_id=team_id,
            data={"reason": "account_deleted", "previous_status": previous_status},
        )

    if has_avatar:
        await record_audit(
            database,
            action="user.avatar_deleted",
            target_type="user",
            target_id=user_id,
            actor_id=user_id,
            data={"reason": "account_deleted"},
        )
