from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.invitation import Invitation
from todo_api.models.task_list import TaskList
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.services.teams.permissions import eligible_team_member_query
from todo_api.services.soft_delete.list_is_live import list_is_live
from todo_api.services.soft_delete.team_is_live import team_is_live

from .exceptions import InvitationDeliveryCancelled
from .invitation_delivery_content import InvitationDeliveryContent


async def prepare_invitation_delivery(
    database: AsyncSession,
    invitation: Invitation,
    channel: str,
) -> InvitationDeliveryContent:
    if channel not in {"email", "in_app"}:
        raise InvitationDeliveryCancelled("Unsupported delivery channel.")

    if invitation.recipient_id is not None:
        recipient = await database.get(
            User,
            invitation.recipient_id,
        )

        if recipient is None:
            raise InvitationDeliveryCancelled(
                "The recipient account no longer exists."
            )

    else:
        result = await database.scalars(
            select(User).where(
                func.lower(User.email) == invitation.recipient_email,
            ).limit(2)
        )
        recipients = list(result.all())

        if len(recipients) > 1:
            raise InvitationDeliveryCancelled(
                "The recipient identity is ambiguous."
            )

        recipient = recipients[0] if recipients else None

    if recipient is not None:
        if not recipient.is_active:
            raise InvitationDeliveryCancelled(
                "The recipient account is deactivated."
            )

        if (
            recipient.email.strip().lower()
            != invitation.recipient_email
        ):
            raise InvitationDeliveryCancelled(
                "The recipient email no longer matches."
            )

    if channel == "in_app":
        if recipient is None:
            raise InvitationDeliveryCancelled(
                "An account is required for in-app delivery."
            )

        if not recipient.in_app_notifications:
            raise InvitationDeliveryCancelled(
                "In-app notifications are disabled."
            )

    elif recipient is not None and not recipient.email_notifications:
        raise InvitationDeliveryCancelled(
            "Email notifications are disabled."
        )

    if invitation.team_id is not None:
        team = await database.scalar(
            select(Team)
            .where(Team.id == invitation.team_id, team_is_live())
            .execution_options(populate_existing=True)
        )

        if team is None:
            raise InvitationDeliveryCancelled(
                "The team no longer exists."
            )

        title = "Team invitation"
        message = (
            f'You have been invited to join the team "{team.name}".'
        )
        event_type = "team_invitation"
        team_id = team.id

    else:
        if invitation.list_id is None:
            raise InvitationDeliveryCancelled(
                "The invitation has no destination."
            )

        task_list = await database.scalar(
            select(TaskList)
            .where(TaskList.id == invitation.list_id, list_is_live())
            .execution_options(populate_existing=True)
        )

        if task_list is None:
            raise InvitationDeliveryCancelled(
                "The list no longer exists."
            )

        if task_list.archived_at is not None:
            raise InvitationDeliveryCancelled(
                "The list is archived."
            )

        if task_list.team_id is not None:
            if recipient is None:
                raise InvitationDeliveryCancelled(
                    "Team-list invitations require an existing member."
                )

            eligible_recipient = eligible_team_member_query(
                task_list.team_id,
                recipient.id,
            )

            if await database.scalar(eligible_recipient) is None:
                raise InvitationDeliveryCancelled(
                    "The recipient is no longer eligible for this team list."
                )

        title = "List invitation"
        message = (
            f'You have been invited to join the list "{task_list.name}" '
            f"with {invitation.list_role} access."
        )
        event_type = "list_invitation"
        team_id = task_list.team_id

    return InvitationDeliveryContent(
        recipient_id=recipient.id if recipient is not None else None,
        recipient_email=invitation.recipient_email,
        title=title,
        message=message,
        event_type=event_type,
        data={
            "invitation_id": invitation.id,
            "invitation_version": invitation.version,
            "team_id": team_id,
            "list_id": invitation.list_id,
            "list_role": invitation.list_role,
            "actor_id": invitation.invited_by_id,
        },
    )
