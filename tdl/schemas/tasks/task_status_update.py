from pydantic import BaseModel, ConfigDict

from tdl.enums.task_status import TaskStatus

class TaskStatusUpdate(BaseModel):
    Status: TaskStatus

    model_config = ConfigDict(extra="forbid")