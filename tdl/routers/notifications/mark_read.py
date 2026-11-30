from typing import Annotated
from fastapi import APIRouter, Path
from tdl.schemas.notifications import NotificationResponse
from tdl.services.notifications import notification_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_as_read(
    notification_id: Annotated[
        str,
        Path(min_length=32, max_length=32, pattern="^[0-9a-f]{32}$"),
    ],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await notification_service.mark_as_read(
        database=database,
        user_id=current_user.id,
        notification_id=notification_id,
    )
