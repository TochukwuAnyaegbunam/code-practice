from pydantic import BaseModel, ConfigDict, Field

class TaskReorder(BaseModel):
    before_task_id: int | None = Field(
        ...,
        gt=0,
        strict=True,
    )

    model_config = ConfigDict(extra="forbid")