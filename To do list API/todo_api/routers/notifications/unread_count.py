from fastapi import APIRouter
from todo_api.schemas.notifications import UnreadCountResponse
from todo_api.services.notifications import notification_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.get("/unread-count", response_model=UnreadCountResponse)
async def count_unread_notifications(
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await notification_service.count_unread(
        database=database,
        user_id=current_user.id,
    )
