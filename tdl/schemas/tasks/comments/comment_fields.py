from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, field_validator

class CommentFields(BaseModel):
    body: str = Field(min_length=1, max_length=5000)

    mentioned_user_ids: list[
        Annotated[int, Field(strict=True, gt=0)]
    ] = Field(default_factory=list, max_length=20)

    model_config = ConfigDict(extra="forbid")

    @field_validator("body", mode="before")
    @classmethod
    def strip_body(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("mentioned_user_ids")
    @classmethod
    def remove_duplicate_mentions(cls, values: list[int]) -> list[int]:
        return list(dict.fromkeys(values))