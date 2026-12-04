from datetime import datetime, timezone

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.notifications import Notification
from todo_api.models.task_list import TaskList

from .cancel_invitation_deliveries import cancel_invitation_deliveries
from .purge_invitation_notifications import purge_invitation_notifications


async def cleanup_account_invitations(
    database: AsyncSession,
    user_id: int,
    email: str,
) -> None:
    await database.flush()

    email = email.strip().lower()
    now = int(datetime.now(timezone.utc).timestamp())

    owned_lists = select(TaskList.id).where(
        TaskList.owner_id == user_id,
    )

    deletion_scope = or_(
        Invitation.recipient_id == user_id,
        Invitation.recipient_email == email,
        Invitation.list_id.in_(owned_lists),
    )

    affected_ids = select(Invitation.id).where(
        or_(
            deletion_scope,
            Invitation.invited_by_id == user_id,
        )
    )

    await purge_invitation_notifications(
        database,
        affected_ids,
    )

    await cancel_invitation_deliveries(
        database,
        affected_ids,
    )

    await database.execute(
        update(Invitation).where(
            Invitation.invited_by_id == user_id,
            Invitation.status.in_(
                [
                    InvitationStatus.PENDING.value,
                    InvitationStatus.EXPIRED.value,
                ]
            ),
        ).values(
            status=InvitationStatus.REVOKED.value,
            closed_at=now,
            version=Invitation.version + 1,
        ),
        execution_options={"synchronize_session": False},
    )

    await database.execute(
        delete(Invitation).where(deletion_scope),
        execution_options={"synchronize_session": False},
    )

    await database.execute(
        update(Invitation).where(
            Invitation.invited_by_id == user_id,
        ).values(
            invited_by_id=None,
        ),
        execution_options={"synchronize_session": False},
    )

    for model in (NotificationDelivery, Notification):
        await database.execute(
            update(model).where(
                model.event_type.in_(
                    ["team_invitation", "list_invitation"]
                ),
                model.data["actor_id"].as_integer() == user_id,
            ).values(
                data=func.json_remove(
                    model.data,
                    "$.actor_id",
                ),
            ),
            execution_options={"synchronize_session": False},
        )