from typing import Annotated

from fastapi import APIRouter, Path

from todo_api.schemas.audit import AuditLogResponse
from todo_api.services.audit.get_audit_log import (
    get_audit_log as get_audit_log_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.get("/{audit_id}", response_model=AuditLogResponse)
async def get_audit_log(
    audit_id: Annotated[
        str,
        Path(pattern=r"^[0-9a-f]{32}$"),
    ],
    database: DatabaseSession,
    current_user: CurrentUser,
) -> AuditLogResponse:
    return await get_audit_log_service(
        database=database,
        audit_id=audit_id,
        current_user=current_user,
    )