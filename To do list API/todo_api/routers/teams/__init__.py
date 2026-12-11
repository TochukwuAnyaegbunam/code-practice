from fastapi import APIRouter

from .delete_team import router as delete_team_router

from .transfer_ownership import router as transfer_ownership_router

from .create_team import router as create_team_router
from .list_teams import router as list_teams_router
from .list_members import router as list_members_router
from .add_member import router as add_member_router
from .remove_member import router as remove_member_router
from .create_invitation import router as create_invitation_router
from .list_invitations import router as list_invitations_router


router = APIRouter(prefix='/teams', tags=['Teams'])

router.include_router(create_team_router)
router.include_router(delete_team_router)
router.include_router(list_teams_router)
router.include_router(list_members_router)
router.include_router(add_member_router)
router.include_router(remove_member_router)

router.include_router(transfer_ownership_router)
router.include_router(create_invitation_router)
router.include_router(list_invitations_router)

__all__ = ["router"]
