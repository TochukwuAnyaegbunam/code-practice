from pydantic import BaseModel, Field

from .task_response import TaskResponse

class SubtaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)