from pydantic import BaseModel, Field

from .audit_log_response import AuditLogResponse


class AuditLogPage(BaseModel):
    items: list[AuditLogResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)