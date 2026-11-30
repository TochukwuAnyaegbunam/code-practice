import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from todo_api.authentication import create_access_token,password_verification,hash_token
from todo_api.models.user import User
from todo_api.models.revoked_token import RevokedToken
from todo_api.schemas.users.token_response import TokenResponse
from todo_api.schemas.users.user_login import UserLogin
from todo_api.services.users.exceptions import (
    EmailNotVerifiedError,
    InvalidCredentialsError,
    InvalidAccessTokenError,
    AccountDeactivatedError
)
from todo_api.services.transactions import commit_changes
from todo_api.config import settings

#This is the login logic
async def login(
    database: AsyncSession,
    login_data: UserLogin,
) -> TokenResponse:
    user = await database.scalar(
        select(User).where(User.username == login_data.username)
    )

    if user is None or not await password_verification(
        login_data.password,
        user.password,
    ):
        raise InvalidCredentialsError()

    if not user.is_active:
        raise AccountDeactivatedError()

    if not user.email_verified:
        raise EmailNotVerifiedError(
            "Verify your email before logging in"
        )

    token = await create_access_token(
        user.id,
        user.token_version,
    )

    return TokenResponse(access_token=token)

#This is the logout logic
async def logout(
    database: AsyncSession,
    token: str,
) -> None:
    try:
        payload = jwt.decode(
            token,
            settings.key,
            algorithms=["HS256"],
            options={"require": ["sub", "exp", "token_version"]},
        )

        expires_at = int(payload["exp"])

    except (jwt.InvalidTokenError, ValueError, TypeError) as error:
        raise InvalidAccessTokenError() from error

    token_hash = await hash_token(token)

    revoked_token = RevokedToken(
        token_hash=token_hash,
        expires_at=expires_at,
    )

    database.add(revoked_token)

    try:
        await commit_changes(database)
    except IntegrityError:
        existing_token = await database.get(
            RevokedToken,
            token_hash,
        )

        if existing_token is None:
            raise