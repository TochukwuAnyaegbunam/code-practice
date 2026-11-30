from pydantic import BaseModel, ConfigDict, Field


class TaskOwnershipTransfer(BaseModel):
    new_owner_id: int = Field(gt=0)

    model_config = ConfigDict(extra="forbid")
