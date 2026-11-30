from datetime import datetime, timezone
from pydantic import AwareDatetime, BaseModel, field_validator

from .comment_mention_response import CommentMentionResponse

class CommentResponse(BaseModel):
    id: int
    task_id: int
    author_id: int
    author_username: str
    body: str
    version: int
    created_at: AwareDatetime
    updated_at: AwareDatetime
    mentions: list[CommentMentionResponse]

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def timestamp_to_datetime(cls, value: object) -> object:
        if isinstance(value, int):
            return datetime.fromtimestamp(value, timezone.utc)

        return value