from datetime import datetime, timezone
from typing import Any

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    field_validator,
)


class AuditLogResponse(BaseModel):
    id: str
    actor_id: int | None
    action: str
    target_type: str
    target_id: str
    list_id: int | None
    team_id: int | None
    data: dict[str, Any]
    created_at: AwareDatetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("created_at", mode="before")
    @classmethod
    def convert_timestamp(cls, value: object) -> object:
        if isinstance(value, int):
            return datetime.fromtimestamp(value, timezone.utc)

        return value