from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.invitation import Invitation
from todo_api.models.label import Label
from todo_api.models.task_list_member import TaskListMember
from todo_api.models.team_members import TeamMembers
from todo_api.services.audit import record_audit
from todo_api.services.invitations.purge_invitation_notifications import (
    purge_invitation_notifications,
)


async def purge_container_relations(
    database: AsyncSession,
    resource_type: TrashResourceType,
    resource: Any,
    now: int,
) -> None:
    if resource_type not in (TrashResourceType.LIST, TrashResourceType.TEAM):
        return

    list_id = resource.id if resource_type == TrashResourceType.LIST else None
    team_id = resource.id if resource_type == TrashResourceType.TEAM else resource.team_id
    details = {
        "reason": "retention_expired",
        "deletion_batch_id": resource.deletion_batch_id,
        "deleted_by_id": resource.deleted_by_id,
        "deleted_at": resource.deleted_at,
        "purge_after": resource.purge_after,
        "purged_at": now,
    }
    invite_scope = (
        Invitation.list_id == resource.id
        if resource_type == TrashResourceType.LIST
        else Invitation.team_id == resource.id
    )
    invitations = await database.execute(
        select(Invitation.id, Invitation.status).where(invite_scope)
    )
    for invitation_id, status in invitations.all():
        await record_audit(
            database, action="invitation.purged", target_type="invitation",
            target_id=invitation_id, actor_id=None, list_id=list_id, team_id=team_id,
            data={**details, "previous_status": status},
        )
    await purge_invitation_notifications(
        database, select(Invitation.id).where(invite_scope),
    )
    await database.execute(
        delete(Invitation).where(invite_scope),
        execution_options={"synchronize_session": False},
    )

    if resource_type == TrashResourceType.LIST:
        members = await database.execute(
            select(TaskListMember.user_id, TaskListMember.role).where(
                TaskListMember.list_id == resource.id,
            )
        )
        for user_id, previous_role in members.all():
            await record_audit(
                database, action="list.member_removed", target_type="user",
                target_id=user_id, actor_id=None, list_id=list_id, team_id=team_id,
                data={**details, "previous_explicit_role": previous_role, "explicit_role": None},
            )
        await database.execute(
            delete(TaskListMember).where(TaskListMember.list_id == resource.id),
            execution_options={"synchronize_session": False},
        )
    else:
        members = await database.scalars(
            select(TeamMembers.user_id).where(TeamMembers.team_id == resource.id)
        )
        for user_id in members.all():
            await record_audit(
                database, action="team.member_removed", target_type="user",
                target_id=user_id, actor_id=None, team_id=team_id, data=details,
            )
        await database.execute(
            delete(TeamMembers).where(TeamMembers.team_id == resource.id),
            execution_options={"synchronize_session": False},
        )

        labels = await database.scalars(
            select(Label.id).where(Label.team_id == resource.id)
        )
        for label_id in labels.all():
            await record_audit(
                database, action="label.purged", target_type="label",
                target_id=label_id, actor_id=None, team_id=team_id, data=details,
            )
        await database.execute(
            delete(Label).where(Label.team_id == resource.id),
            execution_options={"synchronize_session": False},
        )
