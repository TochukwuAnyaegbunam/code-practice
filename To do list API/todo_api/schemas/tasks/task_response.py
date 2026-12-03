from datetime import datetime, timezone
from pydantic import AwareDatetime,BaseModel,ConfigDict,field_validator,Field

from todo_api.enums.task_priority import TaskPriority
from todo_api.enums.task_status import TaskStatus

class TaskResponse(BaseModel):
    id: int
    Name: str
    Description: str | None
    Status: TaskStatus
    priority: TaskPriority
    created_at: AwareDatetime
    updated_at: AwareDatetime
    user_id: int
    creator_id: int | None
    owner_id: int
    team_id: int | None
    parent_task_id: int | None
    due_at: AwareDatetime | None
    reminder_at: AwareDatetime | None
    due_reminder_minutes: int
    overdue_reminder_minutes: int
    list_id:int| None
    position: int = Field(ge=0)

    model_config = ConfigDict(from_attributes=True)

    @field_validator("due_at", "reminder_at", "created_at", "updated_at", mode="before")
    @classmethod
    def timestamp_to_datetime(cls, value: object) -> object:
        if isinstance(value, int):
            return datetime.fromtimestamp(value, timezone.utc)

        return value