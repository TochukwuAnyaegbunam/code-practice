from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

TaskId = Annotated[
    int,
    Field(gt=0, strict=True),
]

class BulkTaskSelection(BaseModel):
    task_ids: list[TaskId] = Field(
        min_length=1,
        max_length=100,
    )

    model_config = ConfigDict(extra="forbid")

    @field_validator("task_ids")
    @classmethod
    def reject_duplicates(cls, value: list[int]) -> list[int]:
        if len(value) != len(set(value)):
            raise ValueError("Each task ID must appear only once")

        return value