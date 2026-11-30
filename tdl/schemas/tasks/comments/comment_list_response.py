from pydantic import BaseModel, Field

from .comment_response import CommentResponse

class CommentListResponse(BaseModel):
    items: list[CommentResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)