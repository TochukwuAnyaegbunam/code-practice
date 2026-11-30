from datetime import datetime, timezone
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from todo_api.enums.task_priority import TaskPriority


class TaskFields(BaseModel):
    Name: str = Field(min_length=10, max_length=20)
    Description: str | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    due_at: AwareDatetime | None = None
    reminder_at: AwareDatetime | None = None
    due_reminder_minutes: int = Field(default=30, ge=0)
    overdue_reminder_minutes: int = Field(default=30, ge=0)

    model_config = ConfigDict(extra="forbid")
    @field_validator("due_at", "reminder_at")
    @classmethod
    def normalize_datetime(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        if value is None:
            return None

        return value.astimezone(timezone.utc)