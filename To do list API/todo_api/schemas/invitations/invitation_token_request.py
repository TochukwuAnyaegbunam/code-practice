from pydantic import BaseModel, ConfigDict, Field


class InvitationTokenRequest(BaseModel):
    token: str = Field(
        min_length=1,
        max_length=4096,
    )

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )