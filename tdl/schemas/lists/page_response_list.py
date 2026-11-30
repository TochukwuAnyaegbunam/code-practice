from pydantic import BaseModel
from .response_list import ResponseList

class PageResponseList(BaseModel):
    items: list[ResponseList]
    total: int
    limit: int
    offset: int