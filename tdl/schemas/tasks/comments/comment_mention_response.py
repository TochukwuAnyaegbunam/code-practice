from pydantic import BaseModel

class CommentMentionResponse(BaseModel):
    user_id: int
    username: str