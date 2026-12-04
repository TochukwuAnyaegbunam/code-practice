from datetime import datetime, timezone

from sqlalchemy import and_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.user import User

from .exceptions import InvitationExpiredError
from .expire_invitations import expire_invitations
from .queue_invitation_deliveries import queue_invitation_deliveries


async def bind_verified_invitations(
    database: AsyncSession,
    user_id: int,
) -> None:
    await database.flush()

    email = await database.scalar(
        update(User).where(
            User.id == user_id,
            User.is_active.is_(True),
            User.email_verified.is_(True),
        ).values(
            token_version=User.token_version,
        ).returning(
            User.email,
        ).execution_options(synchronize_session=False)
    )

    if email is None:
        return

    email = email.strip().lower()

    scope = and_(
        Invitation.recipient_email == email,
        or_(
            Invitation.recipient_id.is_(None),
            Invitation.recipient_id == user_id,
        ),
    )

    await expire_invitations(database, scope)

    now = int(datetime.now(timezone.utc).timestamp())

    result = await database.scalars(
        select(Invitation).where(
            scope,
            Invitation.status == InvitationStatus.PENDING.value,
            Invitation.expires_at > now,
        ).execution_options(populate_existing=True)
    )

    for invitation in result.all():
        invitation.recipient_id = user_id
        await database.flush()

        try:
            await queue_invitation_deliveries(
                database,
                invitation,
                include_email=False,
            )

        except InvitationExpiredError:
            await expire_invitations(
                database,
                Invitation.id == invitation.id,
            )