from datetime import datetime, timezone
from sqlite3 import SQLITE_CONSTRAINT_UNIQUE

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.config import settings
from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.user import User
from todo_api.schemas.invitations import InvitationResponse
from todo_api.services.invitations.exceptions import (
    InvitationConflictError,
    InvitationScopeError,
)
from todo_api.services.invitations.permissions import (
    invitation_actor_filter,
    invitation_management_filter,
)

from todo_api.services.transactions import commit_changes

from .lock_invitation_actor import lock_invitation_actor
from .cancel_invitation_deliveries import cancel_invitation_deliveries
from .queue_invitation_deliveries import queue_invitation_deliveries
from .validate_invitation_recipient import validate_invitation_recipient


async def create_invitation(
    database: AsyncSession,
    current_user: User,
    recipient_email: str,
    *,
    team_id: int | None = None,
    list_id: int | None = None,
    list_role: str | None = None,
) -> InvitationResponse:
    try:
        if team_id is not None and list_role is not None:
            raise InvitationScopeError(
                "Team invitations cannot specify a list role."
            )

        if list_id is not None and list_role not in {"editor", "viewer"}:
            raise InvitationScopeError(
                "List invitations require an editor or viewer role."
            )

        await lock_invitation_actor(database, current_user)

        email = recipient_email.strip().lower()

        recipient = await validate_invitation_recipient(
            database,
            current_user,
            email,
            team_id=team_id,
            list_id=list_id,
        )

        now = int(datetime.now(timezone.utc).timestamp())

        destination_filter = (
            Invitation.team_id == team_id
            if team_id is not None
            else Invitation.list_id == list_id
        )

        expired_result = await database.scalars(
            update(Invitation).where(
                destination_filter,
                Invitation.recipient_email == email,
                Invitation.status == InvitationStatus.PENDING.value,
                Invitation.expires_at <= now,
            ).values(
                status=InvitationStatus.EXPIRED.value,
                closed_at=now,
                version=Invitation.version + 1,
            ).returning(
                Invitation.id,
            ),
            execution_options={"synchronize_session": False},
        )

        expired_ids = list(expired_result.all())

        await cancel_invitation_deliveries(
            database,
            expired_ids,
        )

        invitation = Invitation(
            recipient_email=email,
            recipient_id=(
                recipient.id
                if recipient is not None
                else None
            ),
            invited_by_id=current_user.id,
            team_id=team_id,
            list_id=list_id,
            list_role=list_role,
            status=InvitationStatus.PENDING.value,
            version=0,
            created_at=now,
            expires_at=now + settings.invitation_expire_hours * 3600,
        )

        database.add(invitation)
        await database.flush()

        permitted_id = await database.scalar(
            select(Invitation.id).where(
                Invitation.id == invitation.id,
                invitation_management_filter(current_user),
                invitation_actor_filter(current_user),
            )
        )

        if permitted_id is None:
            raise InvitationConflictError()

        await queue_invitation_deliveries(
            database,
            invitation,
        )

        response = InvitationResponse.model_validate(invitation)

        await commit_changes(database)
        return response

    except IntegrityError as error:
        await database.rollback()

        if (
            getattr(error.orig, "sqlite_errorcode", None)
            == SQLITE_CONSTRAINT_UNIQUE
        ):
            raise InvitationConflictError(
                "A pending invitation already exists for this email "
                "and destination."
            ) from error

        raise

    except BaseException:
        await database.rollback()
        raise