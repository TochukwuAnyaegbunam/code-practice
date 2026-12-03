from pydantic import BaseModel, Field

from .task_response import TaskResponse


class TaskSearchResponse(BaseModel):
    items: list[TaskResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)