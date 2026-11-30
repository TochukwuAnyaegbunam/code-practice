from pydantic import BaseModel, ConfigDict, Field

class CreateList(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    team_id: int | None = Field(default=None, gt=0)

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )