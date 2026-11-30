from fastapi import APIRouter
from tdl.schemas.notifications import MarkAllReadResponse
from tdl.services.notifications import notification_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.patch("/read-all", response_model=MarkAllReadResponse)
async def mark_all_notifications_as_read(
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await notification_service.mark_all_as_read(
        database=database,
        user_id=current_user.id,
    )
