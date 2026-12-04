from pydantic import BaseModel, ConfigDict, Field

from todo_api.enums.invitation_status import InvitationStatus


class InvitationListQuery(BaseModel):
    status: InvitationStatus | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    model_config = ConfigDict(extra="forbid")