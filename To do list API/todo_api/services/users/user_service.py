import smtplib
import jwt
from urllib.parse import urlencode,quote

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import create_email_verification_token,store_password,password_verification
from todo_api.config import settings
from todo_api.services.users.email_service import send_verification_email
from todo_api.models.user import User
from todo_api.schemas.users.user_request import UserRequest
from todo_api.schemas.users.user_login import UserLogin
from todo_api.schemas.users.profile_response import ProfileResponse
from todo_api.schemas.users.profile_update import ProfileUpdate
from todo_api.services.users.exceptions import DuplicateAccountError,EmailDeliveryError,InvalidCredentialsError,InvalidVerificationTokenError,MissingEmailError
from todo_api.services.transactions import commit_changes
from todo_api.services.invitations.bind_verified_invitations import (
    bind_verified_invitations,
)

#This is the service for sending verification link
async def _send_verification_link(user: User) -> None:
    token = await create_email_verification_token(
        user.id,
        user.email,
    )

    verification_link = (
        f"{settings.api_base_url.rstrip('/')}/users/verify-email?"+ urlencode({"token": token})
    )

    try:
        await send_verification_email(user.email, verification_link)
    except (smtplib.SMTPException, OSError) as error:
        raise EmailDeliveryError() from error

#This is the user registration service
async def register(
    database: AsyncSession,
    user_data: UserRequest,
) -> User:
    email = str(user_data.email)

    user = User(
        username=user_data.username,
        email=email,
        password=await store_password(user_data.password),
        email_verified=False,
    )

    database.add(user)

    try:
        await commit_changes(database)
    except IntegrityError as error:
        existing_user_id = await database.scalar(
            select(User.id).where(
                or_(
                    User.username == user_data.username,
                    User.email == email,
                )
            )
        )

        if existing_user_id is not None:
            raise DuplicateAccountError() from error

        raise

    try:
        await _send_verification_link(user)
    except EmailDeliveryError as error:
        raise EmailDeliveryError(
            "Your account was created, but the verification email "
            "could not be sent."
        ) from error

    return user

#This is the email verification service
async def verify_email(
    database: AsyncSession,
    token: str,
) -> bool:
    try:
        payload = jwt.decode(
            token,
            settings.key,
            algorithms=["HS256"],
            audience="email-verification",
            options={"require": ["sub", "email", "aud", "exp"]},
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError) as error:
        raise InvalidVerificationTokenError() from error

    try:
        user = await database.get(User, user_id)

        if user is None or user.email != payload["email"]:
            raise InvalidVerificationTokenError()

        verified_now = not user.email_verified
        user.email_verified = True

        await bind_verified_invitations(
            database,
            user.id,
        )

        await commit_changes(database)

        return verified_now

    except BaseException:
        await database.rollback()
        raise

    
#This is the resend verification email service
async def resend_verification(
    database: AsyncSession,
    login_data: UserLogin,
) -> bool:
    user = await database.scalar(
        select(User).where(User.username == login_data.username)
    )

    if user is None or not await password_verification(
        login_data.password,
        user.password,
    ):
        raise InvalidCredentialsError()

    if user.email_verified:
        return False

    if not user.email:
        raise MissingEmailError()

    await _send_verification_link(user)

    return True

#This is the profile response service
async def get_profile(current_user: User) -> ProfileResponse:
    profile=ProfileResponse.model_validate(current_user)

    if current_user.avatar_key:
        key=quote(current_user.avatar_key,safe="")

        profile.avatar_url=(f"{settings.api_base_url.rstrip('/')}/media/avatars/{key}")

    return profile


async def update_profile(
    database: AsyncSession,
    current_user: User,
    profile_data: ProfileUpdate,
) -> ProfileResponse:
    changes = profile_data.model_dump(exclude_unset=True)

    if changes:
        for field, value in changes.items():
            setattr(current_user, field, value)

        await commit_changes(database)
        await database.refresh(current_user)

    return await get_profile(current_user)