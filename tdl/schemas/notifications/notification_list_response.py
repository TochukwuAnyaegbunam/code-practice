from pydantic import BaseModel

from .notification_response import NotificationResponse


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    total: int
    limit: int
    offset: int
