from .move_list import router as move_list_router
from fastapi import APIRouter

from .transfer_ownership import router as transfer_ownership_router

from .create_task import router as create_task_router
from .list_tasks import router as list_tasks_router
from .get_task import router as get_task_router
from .update_task import router as update_task_router
from .delete_task import router as delete_task_router
from .assign_task import router as assign_task_router
from .update_status import router as update_status_router
from .comments import router as comments_router
from .attachments import router as attachments_router


router = APIRouter(prefix='/tasks', tags=['Tasks'])

router.include_router(create_task_router)
router.include_router(list_tasks_router)
router.include_router(get_task_router)
router.include_router(update_task_router)
router.include_router(delete_task_router)
router.include_router(assign_task_router)
router.include_router(update_status_router)
router.include_router(transfer_ownership_router)
router.include_router(move_list_router)
router.include_router(comments_router)
router.include_router(attachments_router)



__all__ = ["router"]
