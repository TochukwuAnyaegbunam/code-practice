from fastapi import APIRouter

from .accept_invitation import router as accept_invitation_router
from .accept_invitation_from_token import router as accept_token_router
from .decline_invitation import router as decline_invitation_router
from .decline_invitation_from_token import router as decline_token_router
from .list_invitations import router as list_invitations_router
from .resend_invitation import router as resend_invitation_router
from .revoke_invitation import router as revoke_invitation_router


router = APIRouter(
    prefix="/invitations",
    tags=["Invitations"],
)

router.include_router(accept_token_router)
router.include_router(decline_token_router)
router.include_router(accept_invitation_router)
router.include_router(decline_invitation_router)
router.include_router(list_invitations_router)
router.include_router(resend_invitation_router)
router.include_router(revoke_invitation_router)

__all__ = ["router"]