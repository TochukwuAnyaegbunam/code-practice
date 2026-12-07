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
from .subtasks import router as subtasks_router
from .labels import router as task_labels_router
from .reorder_task import router as reorder_task_router
from .bulk_resolve_tasks import router as bulk_resolve_tasks_router
from .bulk_move_tasks import router as bulk_move_tasks_router
from .search_tasks import router as search_tasks_router
from .get_task_activity import router as get_task_activity_router


router = APIRouter(prefix='/tasks', tags=['Tasks'])


router.include_router(search_tasks_router)
router.include_router(bulk_resolve_tasks_router)
router.include_router(bulk_move_tasks_router)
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
router.include_router(subtasks_router)
router.include_router(task_labels_router)
router.include_router(reorder_task_router)
router.include_router(get_task_activity_router)

__all__ = ["router"]
