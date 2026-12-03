from datetime import date

from pydantic import BaseModel, Field


class ListDateRangeSummaryResponse(BaseModel):
    list_id: int = Field(gt=0)
    date_from: date
    date_to: date
    timezone: str

    total: int = Field(ge=0)
    resolved: int = Field(ge=0)
    pending: int = Field(ge=0)
    postponed: int = Field(ge=0)
    in_progress: int = Field(ge=0)