from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

import jwt
from pwdlib import PasswordHash
from starlette.concurrency import run_in_threadpool

from todo_api.config import settings

stores_password = PasswordHash.recommended()

async def store_password(password: str) -> str:
    return await run_in_threadpool(stores_password.hash, password)

async def password_verification(password: str, stored_password: str) -> bool:
    return await run_in_threadpool(
        stores_password.verify, password, stored_password
    )

async def create_access_token(user_id: int, token_version: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + timedelta(
            minutes=settings.access_token_expire_minutes
        ),
        "jti": uuid4().hex,
        "token_version": token_version,
    }
    return jwt.encode(payload, settings.key, algorithm="HS256")

async def hash_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()

async def create_email_verification_token(user_id: int, email: str) -> str:
    payload = {"sub": str(user_id),"email": email,"aud": "email-verification","exp": datetime.now(timezone.utc) + timedelta(minutes=30),}
    return jwt.encode(payload, settings.key, algorithm="HS256")

async def create_password_reset_token(
    user_id: int,
    email: str,
    token_version: int,
) -> str:
    payload = {
        "sub": str(user_id),
        "email": email,
        "token_version": token_version,
        "aud": "password-reset",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        "jti": uuid4().hex,
    }
    return jwt.encode(payload, settings.key, algorithm="HS256")