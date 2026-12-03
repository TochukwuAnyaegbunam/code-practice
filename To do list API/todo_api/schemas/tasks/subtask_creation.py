from pydantic import Field

from .task_fields import TaskFields

class SubtaskCreate(TaskFields):
    assignee_id: int | None = Field(
        default=None,
        gt=0,
        strict=True,
    )