from fastapi import APIRouter

from .create_label import router as create_label_router
from .delete_label import router as delete_label_router
from .list_labels import router as list_labels_router
from .update_label import router as update_label_router

router = APIRouter(
    prefix="/labels",
    tags=["Labels"],
)

router.include_router(create_label_router)
router.include_router(list_labels_router)
router.include_router(update_label_router)
router.include_router(delete_label_router)

__all__ = ["router"]