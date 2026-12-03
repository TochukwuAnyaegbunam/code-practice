from fastapi import APIRouter

from .attach_label import router as attach_label_router
from .list_task_labels import router as list_task_labels_router
from .remove_label import router as remove_label_router

router = APIRouter()

router.include_router(attach_label_router)
router.include_router(list_task_labels_router)
router.include_router(remove_label_router)

__all__ = ["router"]