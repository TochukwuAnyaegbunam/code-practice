from pydantic import Field
from .comment_fields import CommentFields

class CommentUpdate(CommentFields):
    version: int = Field(ge=0, strict=True)