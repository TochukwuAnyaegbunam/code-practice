from fastapi import APIRouter

from .create_comment import router as create_comment_router
from .delete_comment import router as delete_comment_router
from .get_comment import router as get_comment_router
from .list_comments import router as list_comments_router
from .update_comment import router as update_comment_router


router = APIRouter()

COMMENT_PREFIX = "/{task_id}/comments"

router.include_router(create_comment_router, prefix=COMMENT_PREFIX)
router.include_router(list_comments_router, prefix=COMMENT_PREFIX)
router.include_router(get_comment_router, prefix=COMMENT_PREFIX)
router.include_router(update_comment_router, prefix=COMMENT_PREFIX)
router.include_router(delete_comment_router, prefix=COMMENT_PREFIX)

__all__ = ["router"]