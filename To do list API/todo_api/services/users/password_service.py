import logging
import jwt
import smtplib
from urllib.parse import urlencode
from sqlalchemy import update,select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import password_verification, store_password,create_password_reset_token
from todo_api.models.user import User
from todo_api.schemas.users.password_change import PasswordChange
from todo_api.schemas.users.password_reset_request import PasswordResetRequest
from todo_api.schemas.users.password_reset_confirmation import PasswordResetConfirmation
from todo_api.services.users.exceptions import CredentialConflictError,InvalidCurrentPasswordError,PasswordUnchangedError,InvalidPasswordResetTokenError
from todo_api.services.transactions import commit_changes
from todo_api.config import settings
from todo_api.services.users.email_service import send_password_reset_email

logger=logging.getLogger(__name__)

#This is the password change service
async def change_password(
    database: AsyncSession,
    current_user: User,
    password_data: PasswordChange,
) -> None:
    if not await password_verification(
        password_data.current_password,
        current_user.password,
    ):
        raise InvalidCurrentPasswordError()

    if password_data.new_password == password_data.current_password:
        raise PasswordUnchangedError()

    new_hash = await store_password(password_data.new_password)

    statement = (
        update(User).where(
            User.id == current_user.id,
            User.password == current_user.password,
            User.token_version == current_user.token_version,
        ).values(
            password=new_hash,
            token_version=User.token_version + 1,
        )
    )

    result = await database.execute(statement)

    if result.rowcount != 1:
        await database.rollback()
        raise CredentialConflictError()

    await commit_changes(database)

#This is the password reset service
async def request_password_reset(
    database: AsyncSession,
    reset_data: PasswordResetRequest,
) -> None:
    user = await database.scalar(
        select(User).where(User.email == str(reset_data.email))
    )

    if(user is None or not user.is_active or not user.email_verified):
        return

    token = await create_password_reset_token(
        user.id,
        user.email,
        user.token_version,
    )

    reset_link = (
        f"{settings.api_base_url.rstrip('/')}/users/reset-password?"+ urlencode({"token": token})
    )

    try:
        await send_password_reset_email(user.email, reset_link)
    except (smtplib.SMTPException, OSError):
        logger.exception("Password reset email delivery failed")

#this is the password reset confirmation service
async def confirm_password_reset(
    database: AsyncSession,
    reset_data: PasswordResetConfirmation,
) -> None:
    try:
        payload = jwt.decode(
            reset_data.token,
            settings.key,
            algorithms=["HS256"],
            audience="password-reset",
            options={"require": ["sub","email","token_version","aud","exp",]},
        )

        user_id = int(payload["sub"])
        token_version = payload["token_version"]

        if (
            type(token_version) is not int
            or not isinstance(payload["email"], str)
        ):
            raise InvalidPasswordResetTokenError()

    except (jwt.InvalidTokenError, ValueError, TypeError) as error:
        raise InvalidPasswordResetTokenError() from error

    user = await database.get(User, user_id)

    if (
        user is None
        or not user.is_active
        or not user.email_verified
        or user.email != payload["email"]
        or user.token_version != token_version
    ):
        raise InvalidPasswordResetTokenError()

    new_hash = await store_password(reset_data.new_password)

    statement = (
        update(User).where(
            User.id == user_id,
            User.is_active.is_(True),
            User.email == payload["email"],
            User.email_verified.is_(True),
            User.token_version == token_version,
        ).values(
            password=new_hash,
            token_version=User.token_version + 1,
        )
    )

    result = await database.execute(statement)

    if result.rowcount != 1:
        await database.rollback()
        raise InvalidPasswordResetTokenError()

    await commit_changes(database)