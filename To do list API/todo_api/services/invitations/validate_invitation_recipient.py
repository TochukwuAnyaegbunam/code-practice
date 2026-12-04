from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_list_member import TaskListMember
from todo_api.models.team_members import TeamMembers
from todo_api.models.user import User
from todo_api.services.lists.permissions import get_active_list

from .exceptions import (
    InvitationConflictError,
    InvitationRecipientNotEligibleError,
)
from .permissions import (
    require_invitation_creation_permission,
    require_list_invitation_recipient,
)


async def validate_invitation_recipient(
    database: AsyncSession,
    current_user: User,
    email: str,
    *,
    team_id: int | None = None,
    list_id: int | None = None,
) -> User | None:
    await require_invitation_creation_permission(
        database,
        current_user,
        team_id=team_id,
        list_id=list_id,
    )

    if email == current_user.email.strip().lower():
        raise InvitationConflictError("You cannot invite yourself.")

    result = await database.scalars(
        select(User).where(
            func.lower(User.email) == email,
        ).limit(2).execution_options(populate_existing=True)
    )
    recipients = list(result.all())

    if len(recipients) > 1:
        raise InvitationConflictError(
            "More than one account matches this email."
        )

    recipient = recipients[0] if recipients else None

    if recipient is not None and not recipient.is_active:
        raise InvitationRecipientNotEligibleError(
            "This account must be reactivated before it can be invited."
        )

    if team_id is not None and recipient is not None:
        member_id = await database.scalar(
            select(TeamMembers.user_id).where(
                TeamMembers.team_id == team_id,
                TeamMembers.user_id == recipient.id,
            )
        )

        if member_id is not None:
            raise InvitationConflictError(
                "This user is already a team member."
            )

    if list_id is not None:
        task_list = await get_active_list(
            database,
            list_id,
            current_user,
            require_management=True,
        )

        await require_list_invitation_recipient(
            database,
            task_list,
            recipient,
        )

        if recipient is not None:
            if recipient.id == task_list.owner_id:
                raise InvitationConflictError(
                    "This user already owns the list."
                )

            member_id = await database.scalar(
                select(TaskListMember.user_id).where(
                    TaskListMember.list_id == list_id,
                    TaskListMember.user_id == recipient.id,
                )
            )

            if member_id is not None:
                raise InvitationConflictError(
                    "This user is already a member of this list."
                )

    return recipient