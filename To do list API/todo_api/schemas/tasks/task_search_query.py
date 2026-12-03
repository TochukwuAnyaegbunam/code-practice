from datetime import date, datetime, timezone
from typing import Self, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from todo_api.enums.task_priority import TaskPriority
from todo_api.enums.task_status import TaskStatus


class TaskSearchQuery(BaseModel):
    list_id: int | None = Field(default=None, gt=0)
    status: TaskStatus | None = None
    title: str | None = Field(
    default=None,
    min_length=1,
    max_length=100,)
    assignee_id: int | None = Field(default=None, gt=0)
    priority: TaskPriority | None = None
    label_id: int | None = Field(default=None, gt=0)
    creator_id: int | None = Field(default=None, gt=0)

    due_date: date | None = Field(
        default=None,
        gt=date.min,
        lt=date.max,
    )
    due_from: AwareDatetime | None = None
    due_to: AwareDatetime | None = None
    sort_by: Literal[
        "created_at",
        "updated_at",
        "due_at",
        "priority",
        "title",
        "position",
    ] = "created_at"

    sort_order: Literal["asc", "desc"] = "desc"

    include_archived: bool = False
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    model_config = ConfigDict(extra="forbid")

    @field_validator("due_from", "due_to")
    @classmethod
    def normalize_datetime(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        if value is None:
            return None

        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def validate_due_filters(self) -> Self:
        if self.due_date is not None and (
            self.due_from is not None
            or self.due_to is not None
        ):
            raise ValueError(
                "due_date cannot be combined with due_from or due_to"
            )

        if (
            self.due_from is not None
            and self.due_to is not None
            and self.due_from >= self.due_to
        ):
            raise ValueError("due_from must be earlier than due_to")

        return self

    @field_validator("title", mode="before")
    @classmethod
    def clean_title(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()

        return value

    @model_validator(mode="after")
    def validate_position_sort(self) -> Self:
        if self.sort_by == "position" and self.list_id is None:
            raise ValueError(
                "list_id is required when sorting by position"
            )

        return self