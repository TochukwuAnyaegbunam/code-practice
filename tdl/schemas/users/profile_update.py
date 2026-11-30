from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class ProfileUpdate(BaseModel):
    display_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )
    timezone: str | None = Field(
        default=None,
        max_length=64,
    )
    email_notifications: bool | None = None
    in_app_notifications: bool | None = None
    task_reminders: bool | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("display_name", "timezone", mode="before")
    @classmethod
    def strip_whitespace(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str | None) -> str | None:
        if value is None:
            return value

        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ValueError(
                "Use a valid timezone"
            ) from error

        return value

    @model_validator(mode="after")
    def reject_null_settings(self) -> "ProfileUpdate":
        required_settings = (
            "timezone",
            "email_notifications",
            "in_app_notifications",
            "task_reminders",
        )

        for field in required_settings:
            if (
                field in self.model_fields_set
                and getattr(self, field) is None
            ):
                raise ValueError(f"{field} cannot be null")

        return self
