from pydantic import Field
from .task_fields import TaskFields

class TaskCreate(TaskFields):
    list_id: int | None = Field(default=None, gt=0)