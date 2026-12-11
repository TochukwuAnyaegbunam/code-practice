from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.invitation import Invitation
from todo_api.models.task_list import TaskList
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.services.soft_delete.invitation_destination_is_live import (
    invitation_destination_is_live,
)
from todo_api.services.invitations.exceptions import (
    InvitationNotFoundError,
    InvitationPermissionError,
    InvitationRecipientNotEligibleError,
    InvitationScopeError,
)
from todo_api.services.lists.permissions import (
    get_active_list,
    list_management_filter,
)
from todo_api.services.teams.permissions import (
    eligible_team_member_query,
    get_accessible_team,
)


def invitation_actor_filter(
    current_user: User,
) -> ColumnElement[bool]:
    actor = select(User.id).where(
        User.id == current_user.id,
        User.email == current_user.email,
        User.is_active.is_(True),
        User.email_verified.is_(True),
        User.token_version == current_user.token_version,
    )

    if current_user.is_admin:
        actor = actor.where(User.is_admin.is_(True))

    return actor.exists()


def invitation_recipient_filter(
    current_user: User,
) -> ColumnElement[bool]:
    email = current_user.email.strip().lower()

    return and_(
        invitation_destination_is_live(),
        Invitation.recipient_email == email,
        or_(
            Invitation.recipient_id.is_(None),
            Invitation.recipient_id == current_user.id,
        ),
    )


def invitation_management_filter(
    current_user: User,
) -> ColumnElement[bool]:
    if current_user.is_admin:
        return invitation_destination_is_live()

    owned_team = (
        select(Team.id).join(
            TeamMembers,
            TeamMembers.team_id == Team.id,
        ).where(
            Team.id == Invitation.team_id,
            Team.creator_id == current_user.id,
            TeamMembers.user_id == current_user.id,
        ).correlate(Invitation).exists()
    )

    owned_list = (
        select(TaskList.id).where(
            TaskList.id == Invitation.list_id,
            list_management_filter(current_user),
        ).correlate(Invitation).exists()
    )

    return and_(
        invitation_destination_is_live(),
        or_(owned_team, owned_list),
    )


def invitation_visibility_filter(
    current_user: User,
) -> ColumnElement[bool]:
    return or_(
        invitation_recipient_filter(current_user),
        invitation_management_filter(current_user),
    )


async def require_invitation_creation_permission(
    database: AsyncSession,
    current_user: User,
    *,
    team_id: int | None = None,
    list_id: int | None = None,
) -> None:
    if (team_id is None) == (list_id is None):
        raise InvitationScopeError()

    if team_id is not None:
        await get_accessible_team(
            database,
            team_id,
            current_user,
            require_owner=True,
        )

    elif list_id is not None:
        await get_active_list(
            database,
            list_id,
            current_user,
            require_management=True,
        )


async def get_visible_invitation(
    database: AsyncSession,
    invitation_id: str,
    current_user: User,
) -> Invitation:
    invitation = await database.scalar(
        select(Invitation).where(
            Invitation.id == invitation_id,
            invitation_visibility_filter(current_user),
        ).execution_options(populate_existing=True)
    )

    if invitation is None:
        raise InvitationNotFoundError()

    return invitation


async def get_managed_invitation(
    database: AsyncSession,
    invitation_id: str,
    current_user: User,
) -> Invitation:
    invitation = await get_visible_invitation(
        database,
        invitation_id,
        current_user,
    )

    permitted_id = await database.scalar(
        select(Invitation.id).where(
            Invitation.id == invitation_id,
            invitation_management_filter(current_user),
        )
    )

    if permitted_id is None:
        raise InvitationPermissionError()

    return invitation


async def get_recipient_invitation(
    database: AsyncSession,
    invitation_id: str,
    current_user: User,
) -> Invitation:
    invitation = await database.scalar(
        select(Invitation).where(
            Invitation.id == invitation_id,
            invitation_recipient_filter(current_user),
        ).execution_options(populate_existing=True)
    )

    if invitation is None:
        raise InvitationNotFoundError()

    return invitation


async def require_list_invitation_recipient(
    database: AsyncSession,
    task_list: TaskList,
    recipient: User | None,
) -> None:
    if task_list.team_id is None:
        return

    if recipient is None:
        raise InvitationRecipientNotEligibleError()

    eligible_recipient = eligible_team_member_query(
        task_list.team_id,
        recipient.id,
    )

    if await database.scalar(eligible_recipient) is None:
        raise InvitationRecipientNotEligibleError()
