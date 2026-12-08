from fastapi import APIRouter

from .get_audit_log import router as get_audit_log_router
from .list_audit_logs import router as list_audit_logs_router


router = APIRouter(
    prefix="/audit-logs",
    tags=["Audit logs"],
)

router.include_router(list_audit_logs_router)
router.include_router(get_audit_log_router)

__all__ = ["router"]