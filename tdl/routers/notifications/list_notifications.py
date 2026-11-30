from typing import Annotated
from fastapi import APIRouter, Query
from tdl.schemas.notifications import NotificationListResponse
from tdl.services.notifications import notification_service
from .dependencies import DatabaseSession, CurrentUser


router = APIRouter()


@router.get("/", response_model=NotificationListResponse)
async def list_notifications(
    database: DatabaseSession,
    current_user: CurrentUser,
    unread_only: Annotated[bool, Query()] = False,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await notification_service.list_notifications(
        database=database,
        user_id=current_user.id,
        unread_only=unread_only,
        limit=limit,
        offset=offset,
    )
