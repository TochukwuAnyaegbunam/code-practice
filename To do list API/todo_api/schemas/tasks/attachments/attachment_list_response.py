from pydantic import BaseModel, Field

from todo_api.constants.attachments import MAX_TASK_ATTACHMENTS

from .attachment_response import AttachmentResponse

class AttachmentListResponse(BaseModel):
    items: list[AttachmentResponse]
    total: int = Field(ge=0, le=MAX_TASK_ATTACHMENTS)