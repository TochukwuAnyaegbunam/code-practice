from datetime import datetime, timezone
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    field_validator,
)

class ResponseList(BaseModel):
    id: int
    name: str
    owner_id: int | None
    team_id: int | None
    archived_at: AwareDatetime | None
    version: int
    created_at: AwareDatetime
    updated_at: AwareDatetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator(
        "archived_at",
        "created_at",
        "updated_at",
        mode="before",
    )
    @classmethod
    def timestamp_to_datetime(cls, value: object) -> object:
        if isinstance(value, int):
            return datetime.fromtimestamp(value, timezone.utc)

        return value