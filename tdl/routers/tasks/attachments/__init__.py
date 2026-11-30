from fastapi import APIRouter

from .delete_attachment import router as delete_attachment_router
from .download_attachment import router as download_attachment_router
from .list_attachments import router as list_attachments_router
from .upload_attachment import router as upload_attachment_router


router = APIRouter()

router.include_router(upload_attachment_router)
router.include_router(list_attachments_router)
router.include_router(download_attachment_router)
router.include_router(delete_attachment_router)

__all__ = ["router"]
