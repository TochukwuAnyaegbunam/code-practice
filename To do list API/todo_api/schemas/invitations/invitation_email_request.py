from pydantic import BaseModel, ConfigDict, EmailStr, field_validator


class InvitationEmailRequest(BaseModel):
    email: EmailStr

    model_config = ConfigDict(extra="forbid")

    @field_validator("email", mode="before")
    @classmethod
    def strip_email(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()