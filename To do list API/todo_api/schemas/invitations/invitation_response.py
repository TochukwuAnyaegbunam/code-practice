from datetime import datetime, timezone
from typing import Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    EmailStr,
    field_validator,
)

from todo_api.enums.invitation_status import InvitationStatus


class InvitationResponse(BaseModel):
    id: str
    recipient_email: EmailStr
    recipient_id: int | None
    invited_by_id: int | None

    team_id: int | None
    list_id: int | None
    list_role: Literal["editor", "viewer"] | None

    status: InvitationStatus
    version: int

    created_at: AwareDatetime
    expires_at: AwareDatetime
    closed_at: AwareDatetime | None

    model_config = ConfigDict(from_attributes=True)

    @field_validator(
        "created_at",
        "expires_at",
        "closed_at",
        mode="before",
    )
    @classmethod
    def timestamp_to_datetime(cls, value: object) -> object:
        if isinstance(value, int):
            return datetime.fromtimestamp(value, timezone.utc)

        return value