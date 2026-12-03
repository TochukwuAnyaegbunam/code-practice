from pydantic import BaseModel, Field

from todo_api.schemas.tasks.task_response import TaskResponse

class BulkMoveResponse(BaseModel):
    items: list[TaskResponse] = Field(min_length=1)
    moved_count: int = Field(ge=0)