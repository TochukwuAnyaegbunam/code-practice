from datetime import datetime, timezone
from typing import Any
from pydantic import AwareDatetime, BaseModel, ConfigDict, field_validator

class NotificationResponse(BaseModel):
    id: str
    event_type: str
    title: str
    message: str
    data: dict[str, Any]
    created_at: AwareDatetime
    read_at: AwareDatetime | None

    model_config = ConfigDict(from_attributes=True)

    @field_validator("created_at", "read_at", mode="before")
    @classmethod
    def timestamp_to_datetime(cls, value: object) -> object:
        if isinstance(value, int):
            return datetime.fromtimestamp(value, timezone.utc)

        return value