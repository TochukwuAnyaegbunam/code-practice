from pydantic import BaseModel, ConfigDict, Field

class TaskMoveList(BaseModel):
    list_id: int | None = Field(..., gt=0)

    model_config = ConfigDict(extra="forbid")