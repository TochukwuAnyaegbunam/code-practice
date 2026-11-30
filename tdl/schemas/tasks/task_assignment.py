from pydantic import BaseModel, ConfigDict, Field

class TaskAssignment(BaseModel):
    assignee_id: int = Field(gt=0)
    team_id: int | None = Field(default=None, gt=0)

    model_config = ConfigDict(extra="forbid")