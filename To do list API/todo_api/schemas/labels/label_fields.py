from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

LabelName = Annotated[
    str,
    Field(strict=True, min_length=1, max_length=100),
]

LabelColor = Annotated[
    str,
    Field(strict=True, pattern=r"^#[0-9A-Fa-f]{6}$"),
]

class LabelFields(BaseModel):
    name: LabelName
    color: LabelColor = "#64748B"

    model_config = ConfigDict(extra="forbid")

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("color", mode="before")
    @classmethod
    def clean_color(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()

        return value