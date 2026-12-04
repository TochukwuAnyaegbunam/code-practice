from pydantic import BaseModel, Field

from .invitation_response import InvitationResponse


class InvitationListResponse(BaseModel):
    items: list[InvitationResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)