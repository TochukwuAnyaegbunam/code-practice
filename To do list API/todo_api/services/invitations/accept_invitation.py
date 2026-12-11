from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.task_list import TaskList
from todo_api.models.task_list_member import TaskListMember
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.schemas.invitations import InvitationResponse
from todo_api.services.activity import record_activity
from todo_api.services.audit import record_audit
from todo_api.services.soft_delete.list_is_live import list_is_live
from todo_api.services.soft_delete.team_is_live import team_is_live
from todo_api.services.lists.exceptions import ListArchivedError
from todo_api.services.transactions import commit_changes

from .close_recipient_invitation import close_recipient_invitation
from .exceptions import InvitationNotFoundError
from .lock_pending_invitation import lock_pending_invitation
from .permissions import require_list_invitation_recipient


async def accept_invitation(
    database: AsyncSession,
    invitation_id: str,
    current_user: User,
    *,
    version: int,
) -> InvitationResponse:
    try:
        invitation = await lock_pending_invitation(
            database,
            invitation_id,
            current_user,
            version=version,
        )

        membership_change = None

        if invitation.team_id is not None:
            team = await database.scalar(
                select(Team)
                .where(Team.id == invitation.team_id, team_is_live())
                .execution_options(populate_existing=True)
            )

            if team is None:
                raise InvitationNotFoundError()

            membership_change = (
                insert(TeamMembers)
                .values(
                    team_id=team.id,
                    user_id=current_user.id,
                )
                .on_conflict_do_nothing(
                    index_elements=["team_id", "user_id"],
                )
                .returning(TeamMembers.user_id)
            )

        else:
            if invitation.list_id is None:
                raise InvitationNotFoundError()

            task_list = await database.scalar(
                select(TaskList)
                .where(TaskList.id == invitation.list_id, list_is_live())
                .execution_options(populate_existing=True)
            )

            if task_list is None:
                raise InvitationNotFoundError()

            if task_list.archived_at is not None:
                raise ListArchivedError()

            await require_list_invitation_recipient(
                database,
                task_list,
                current_user,
            )

            if task_list.owner_id != current_user.id:
                membership_change = (
                    insert(TaskListMember)
                    .values(
                        list_id=task_list.id,
                        user_id=current_user.id,
                        role=invitation.list_role,
                    )
                    .on_conflict_do_nothing(
                        index_elements=["list_id", "user_id"],
                    )
                    .returning(TaskListMember.user_id)
                )

        await close_recipient_invitation(
            database,
            invitation,
            current_user,
            new_status=InvitationStatus.ACCEPTED,
        )

        if membership_change is not None:
            membership_result = await database.execute(membership_change)
            inserted_member_id = membership_result.scalar_one_or_none()

            if (
                invitation.list_id is not None
                and inserted_member_id is not None
            ):
                await record_activity(
                    database,
                    action="list.member_added",
                    actor_id=current_user.id,
                    list_id=invitation.list_id,
                    data={
                        "user_id": current_user.id,
                        "previous_explicit_role": None,
                        "explicit_role": invitation.list_role,
                        "invitation_id": invitation.id,
                    },
                )

            if inserted_member_id is not None:
                await record_audit(
                    database,
                    action=(
                        "team.member_added"
                        if invitation.team_id is not None
                        else "list.member_added"
                    ),
                    target_type="user",
                    target_id=current_user.id,
                    actor_id=current_user.id,
                    list_id=invitation.list_id,
                    team_id=(
                        invitation.team_id
                        if invitation.team_id is not None
                        else task_list.team_id
                    ),
                    data={
                        "invitation_id": invitation.id,
                        "invited_by_id": invitation.invited_by_id,
                        "previous_role": None,
                        "new_role": (
                            "member"
                            if invitation.team_id is not None
                            else invitation.list_role
                        ),
                    },
                )

        await database.refresh(invitation)

        response = InvitationResponse.model_validate(invitation)

        await commit_changes(database)
        return response

    except BaseException:
        await database.rollback()
        raise
