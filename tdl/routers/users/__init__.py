from fastapi import APIRouter

from .login import router as login_router
from .register import router as register_router
from .verify_email import router as verify_email_router
from .resend_verification import router as resend_verification_router
from .logout import router as logout_router
from .change_password import router as change_password_router
from .forgot_password import router as forgot_password_router
from .reset_password import router as reset_password_router
from .get_profile import router as get_profile_router
from .update_profile import router as update_profile_router
from .upload_avatar import router as upload_avatar_router
from .delete_avatar import router as delete_avatar_router
from .deactivate_account import router as deactivate_account_router
from .reactivate_account import router as reactivate_account_router
from .delete_account import router as delete_account_router


router = APIRouter(prefix='/users', tags=['Users'])

router.include_router(login_router)
router.include_router(register_router)
router.include_router(verify_email_router)
router.include_router(resend_verification_router)
router.include_router(logout_router)
router.include_router(change_password_router)
router.include_router(forgot_password_router)
router.include_router(reset_password_router)
router.include_router(get_profile_router)
router.include_router(update_profile_router)
router.include_router(upload_avatar_router)
router.include_router(delete_avatar_router)
router.include_router(deactivate_account_router)
router.include_router(reactivate_account_router)
router.include_router(delete_account_router)

__all__ = ["router"]
