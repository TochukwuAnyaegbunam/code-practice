from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert

from todo_api.config import settings
from todo_api.database import async_session_factory
from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.invitation_delivery import InvitationDelivery
from todo_api.models.notifications import Notification
from todo_api.services.users.email_service import send_notification_email

from .cancel_invitation_deliveries import cancel_invitation_deliveries
from .create_invitation_token import create_invitation_token
from .exceptions import (
    InvitationDeliveryCancelled,
    InvitationExpiredError,
)
from .finish_invitation_delivery import finish_invitation_delivery
from .prepare_invitation_delivery import prepare_invitation_delivery


async def deliver_invitation(
    job_id: str,
    lock_token: str,
) -> None:
    email_payload: tuple[str, str, str] | None = None
    now = int(datetime.now(timezone.utc).timestamp())

    async with async_session_factory() as database:
        job = await database.scalar(
            select(InvitationDelivery).where(
                InvitationDelivery.id == job_id,
                InvitationDelivery.status == "processing",
                InvitationDelivery.lock_token == lock_token,
            )
        )

        if job is None:
            return

        renewed = await database.execute(
            update(InvitationDelivery).where(
                InvitationDelivery.id == job_id,
                InvitationDelivery.status == "processing",
                InvitationDelivery.lock_token == lock_token,
                InvitationDelivery.locked_until > now,
            ).values(
                locked_until=(
                    now + settings.invitation_delivery_lease_seconds
                ),
            ),
            execution_options={"synchronize_session": False},
        )

        if renewed.rowcount != 1:
            await database.rollback()
            return

        try:
            invitation = await database.get(
                Invitation,
                job.invitation_id,
            )

            if invitation is None:
                raise InvitationDeliveryCancelled(
                    "The invitation no longer exists."
                )

            if invitation.version != job.invitation_version:
                raise InvitationDeliveryCancelled(
                    "The invitation version has changed."
                )

            if invitation.status != InvitationStatus.PENDING.value:
                raise InvitationDeliveryCancelled(
                    "The invitation is no longer pending."
                )

            if invitation.expires_at <= now:
                await database.execute(
                    update(Invitation).where(
                        Invitation.id == invitation.id,
                        Invitation.version == job.invitation_version,
                        Invitation.status == InvitationStatus.PENDING.value,
                    ).values(
                        status=InvitationStatus.EXPIRED.value,
                        closed_at=now,
                        version=Invitation.version + 1,
                    ),
                    execution_options={"synchronize_session": False},
                )

                await cancel_invitation_deliveries(
                    database,
                    [invitation.id],
                )

                await database.commit()
                return

            content = await prepare_invitation_delivery(
                database,
                invitation,
                job.channel,
            )

            if job.channel == "in_app":
                if content.recipient_id is None:
                    raise InvitationDeliveryCancelled(
                        "The recipient account is unavailable."
                    )

                event_key = (
                    f"invitation:{invitation.id}:"
                    f"v{invitation.version}:"
                    f"recipient:{content.recipient_id}"
                )

                await database.execute(
                    insert(Notification).values(
                        user_id=content.recipient_id,
                        event_key=event_key,
                        event_type=content.event_type,
                        title=content.title,
                        message=content.message,
                        data=content.data,
                        created_at=now,
                    ).on_conflict_do_nothing(
                        index_elements=["event_key"],
                    )
                )

                completed = await finish_invitation_delivery(
                    database,
                    job_id,
                    lock_token,
                    status="completed",
                )

                if not completed:
                    await database.rollback()
                    return

                await database.commit()
                return

            token = create_invitation_token(invitation)

            url_parts = urlsplit(settings.invitation_response_url)
            query = dict(
                parse_qsl(url_parts.query, keep_blank_values=True)
            )
            query["token"] = token

            invitation_link = urlunsplit(
                url_parts._replace(query=urlencode(query))
            )

            expires_at = datetime.fromtimestamp(
                invitation.expires_at,
                timezone.utc,
            ).isoformat()

            body = (
                f"{content.message}\n\n"
                "Review the invitation using this link:\n"
                f"{invitation_link}\n\n"
                "Sign in with the invited email address. "
                "If you do not have an account, register and verify "
                "that address first.\n\n"
                f"This invitation expires at {expires_at}.\n\n"
                "If you were not expecting this invitation, "
                "you can ignore this email."
            )

            email_payload = (
                content.recipient_email,
                content.title,
                body,
            )

            await database.commit()

        except (
            InvitationDeliveryCancelled,
            InvitationExpiredError,
        ) as error:
            await finish_invitation_delivery(
                database,
                job_id,
                lock_token,
                status="cancelled",
                reason=str(error),
            )

            await database.commit()
            return

    if email_payload is None:
        return

    email, title, body = email_payload

    await send_notification_email(
        email=email,
        title=title,
        body=body,
    )

    async with async_session_factory() as database:
        await finish_invitation_delivery(
            database,
            job_id,
            lock_token,
            status="completed",
        )

        await database.commit()