from pydantic import BaseModel, Field

from todo_api.schemas.tasks.task_response import TaskResponse

class BulkResolveResponse(BaseModel):
    items: list[TaskResponse] = Field(
        min_length=1,
        max_length=100,
    )
    updated_count: int = Field(
        ge=0,
        le=100,
    )