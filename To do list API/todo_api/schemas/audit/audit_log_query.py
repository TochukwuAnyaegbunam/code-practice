from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class AuditLogQuery(BaseModel):
    actor_id: int | None = Field(default=None, gt=0)
    action: str | None = Field(default=None, min_length=1, max_length=64)
    target_type: str | None = Field(
        default=None,
        min_length=1,
        max_length=40,
    )
    target_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
    )
    list_id: int | None = Field(default=None, gt=0)
    team_id: int | None = Field(default=None, gt=0)
    created_from: AwareDatetime | None = None
    created_before: AwareDatetime | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    @model_validator(mode="after")
    def validate_date_range(self) -> "AuditLogQuery":
        if (
            self.created_from is not None
            and self.created_before is not None
            and self.created_from >= self.created_before
        ):
            raise ValueError(
                "created_from must be earlier than created_before"
            )

        return self