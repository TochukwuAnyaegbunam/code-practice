from pydantic import BaseModel, Field


class ListSummaryResponse(BaseModel):
    list_id: int = Field(gt=0)
    total: int = Field(ge=0)
    resolved: int = Field(ge=0)
    pending: int = Field(ge=0)
    postponed: int = Field(ge=0)
    in_progress: int = Field(ge=0)
    overdue: int = Field(ge=0)