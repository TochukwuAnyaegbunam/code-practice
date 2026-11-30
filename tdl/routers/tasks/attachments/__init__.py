from fastapi import APIRouter

from .upload_attachment import router as upload_attachment_router

router = APIRouter()

router.include_router(upload_attachment_router)

__all__ = ["router"]