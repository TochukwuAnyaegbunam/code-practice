from pydantic import BaseModel


class MarkAllReadResponse(BaseModel):
    updated_count: int
