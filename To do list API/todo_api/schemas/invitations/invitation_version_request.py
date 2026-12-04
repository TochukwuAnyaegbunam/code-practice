from pydantic import BaseModel, ConfigDict, Field


class InvitationVersionRequest(BaseModel):
    version: int = Field(
        ge=0,
        strict=True,
    )

    model_config = ConfigDict(extra="forbid")