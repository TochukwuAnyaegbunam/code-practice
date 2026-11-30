from pydantic import BaseModel, ConfigDict, Field


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )
