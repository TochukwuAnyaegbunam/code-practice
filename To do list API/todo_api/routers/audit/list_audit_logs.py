from typing import Annotated

from fastapi import APIRouter, Query

from todo_api.schemas.audit import AuditLogPage, AuditLogQuery
from todo_api.services.audit.list_audit_logs import (
    list_audit_logs as list_audit_logs_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.get("/", response_model=AuditLogPage)
async def list_audit_logs(
    query: Annotated[AuditLogQuery, Query()],
    database: DatabaseSession,
    current_user: CurrentUser,
) -> AuditLogPage:
    return await list_audit_logs_service(
        database=database,
        current_user=current_user,
        query=query,
    )