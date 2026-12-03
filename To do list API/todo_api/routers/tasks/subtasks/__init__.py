from fastapi import APIRouter

from .create_subtask import router as create_subtask_router
from .list_subtasks import router as list_subtasks_router

router = APIRouter()

router.include_router(create_subtask_router)
router.include_router(list_subtasks_router)

__all__ = ["router"]