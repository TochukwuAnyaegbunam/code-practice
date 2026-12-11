from fastapi import APIRouter

from .archive_list import router as archive_list_router
from .create_list import router as create_list_router
from .delete_list import router as delete_list_router
from .get_list import router as get_list_router
from .record_list import router as record_lists_router
from .rename_list import router as rename_list_router
from .restore_list import router as restore_list_router
from .set_member_role import router as set_member_role_router
from .remove_member import router as remove_member_router
from .transfer_ownership import router as transfer_ownership_router
from .get_list_summary import router as get_list_summary_router
from .get_list_date_range_summary import (
    router as get_list_date_range_summary_router,
)
from .create_invitation import router as create_invitation_router
from .list_invitations import router as list_invitations_router
from .get_list_activity import router as get_list_activity_router
from .export_list import router as export_list_router

router = APIRouter(prefix="/lists", tags=["Lists"])

router.include_router(create_list_router)
router.include_router(record_lists_router)
router.include_router(get_list_router)
router.include_router(rename_list_router)
router.include_router(archive_list_router)
router.include_router(restore_list_router)
router.include_router(delete_list_router)
router.include_router(set_member_role_router)
router.include_router(remove_member_router)
router.include_router(transfer_ownership_router)
router.include_router(get_list_summary_router)
router.include_router(get_list_date_range_summary_router)
router.include_router(create_invitation_router)
router.include_router(list_invitations_router)
router.include_router(get_list_activity_router)
router.include_router(export_list_router)


__all__ = ["router"]