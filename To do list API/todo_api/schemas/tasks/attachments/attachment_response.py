from datetime import datetime, timezone
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from todo_api.constants.attachments import MAX_ATTACHMENT_BYTES

class AttachmentResponse(BaseModel):
    id: int
    task_id: int
    uploader_id: int
    original_filename: str
    content_type: str
    size_bytes: int = Field(gt=0, le=MAX_ATTACHMENT_BYTES)
    created_at: AwareDatetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("created_at", mode="before")
    @classmethod
    def timestamp_to_datetime(cls, value: object) -> object:
        if isinstance(value, int):
            return datetime.fromtimestamp(value, timezone.utc)

        return value