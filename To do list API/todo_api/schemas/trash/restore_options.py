from pydantic import BaseModel, ConfigDict, Field


class RestoreOptions(BaseModel):
    fallback_assignee_id: int | None = Field(
        default=None,
        gt=0,
        strict=True,
    )

    model_config = ConfigDict(extra="forbid")
