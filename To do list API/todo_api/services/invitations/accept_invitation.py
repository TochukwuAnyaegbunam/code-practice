from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.task_list import TaskList
from todo_api.models.task_list_member import TaskListMember
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.schemas.invitations import InvitationResponse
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
            team = await database.get(
                Team,
                invitation.team_id,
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
            )

        else:
            if invitation.list_id is None:
                raise InvitationNotFoundError()

            task_list = await database.get(
                TaskList,
                invitation.list_id,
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
                )

        await close_recipient_invitation(
            database,
            invitation,
            current_user,
            new_status=InvitationStatus.ACCEPTED,
        )

        if membership_change is not None:
            await database.execute(membership_change)

        await database.refresh(invitation)

        response = InvitationResponse.model_validate(invitation)

        await commit_changes(database)
        return response

    except BaseException:
        await database.rollback()
        raise