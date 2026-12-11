from fastapi import APIRouter

from .list_tasks import router as list_tasks_router
from .restore_task import router as restore_task_router
from .list_lists import router as list_lists_router
from .restore_list import router as restore_list_router
from .list_teams import router as list_teams_router
from .restore_team import router as restore_team_router
from .list_comments import router as list_comments_router
from .restore_comment import router as restore_comment_router
from .list_attachments import router as list_attachments_router
from .restore_attachment import router as restore_attachment_router


router = APIRouter(prefix="/trash", tags=["Trash"])

router.include_router(list_tasks_router)
router.include_router(restore_task_router)
router.include_router(list_lists_router)
router.include_router(restore_list_router)
router.include_router(list_teams_router)
router.include_router(restore_team_router)
router.include_router(list_comments_router)
router.include_router(restore_comment_router)
router.include_router(list_attachments_router)
router.include_router(restore_attachment_router)

__all__ = ["router"]
