from pydantic import BaseModel, Field

from .label_response import LabelResponse

class LabelListResponse(BaseModel):
    items: list[LabelResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)