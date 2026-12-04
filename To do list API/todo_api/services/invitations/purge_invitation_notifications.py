from collections.abc import Sequence

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.notifications import Notification


async def purge_invitation_notifications(
    database: AsyncSession,
    invitation_ids: Sequence[str] | Select,
) -> None:
    if not isinstance(invitation_ids, Select) and not invitation_ids:
        return

    for model in (NotificationDelivery, Notification):
        await database.execute(
            delete(model).where(
                model.data["invitation_id"].as_string().in_(
                    invitation_ids
                ),
            ),
            execution_options={"synchronize_session": False},
        )