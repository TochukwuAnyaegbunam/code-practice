from pydantic import BaseModel, Field

from .activity_log_response import ActivityLogResponse


class ActivityLogPage(BaseModel):
    items: list[ActivityLogResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)