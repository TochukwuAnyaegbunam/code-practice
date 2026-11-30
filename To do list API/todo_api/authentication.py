from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import *
from sqlalchemy.ext.asyncio import AsyncSession
from pwdlib import PasswordHash
from datetime import datetime,timedelta,timezone
import jwt
from uuid import uuid4
from hashlib import sha256
from asyncio import to_thread

from todo_api.config import settings
from todo_api.database import get_async_database
from todo_api.models.revoked_token import RevokedToken
from todo_api.models.user import User 

stores_password=PasswordHash.recommended()

#This function converts a password into hash for storage
async def store_password(password:str)->str:
    return await to_thread(stores_password.hash,password)

#This function verifies that the supplied pasword is the same as what is stored
async def password_verification(password:str,stored_password:str)->bool:
    return await to_thread(
        stores_password.verify,
        password,
        stored_password
    )

#This creates an acess token after veryfying the username and password
async def create_access_token(user_id:int,token_version:int)->str:
    expires_at=datetime.now(timezone.utc)+timedelta(
        minutes=settings.access_token_expire_minutes
    )

    payload={
        "sub":str(user_id),#This identifies the user the token belongs to
        "exp":expires_at,#This sets when the token expires
        "jti":uuid4().hex,
        "token_version":token_version 
    }

    return jwt.encode(payload,settings.key,algorithm="HS256")

async def hash_token(token:str)->str:
    return sha256(token.encode("utf-8")).hexdigest()

#This checks the token's signature and expiry, read the user ID and find that user in my database
bearer_auth=HTTPBearer(auto_error=False)

async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_auth),
    database: AsyncSession = Depends(get_async_database),
) -> User:
    auth_error=HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid,missing,or expired token",
        headers={"WWW-Authenticate":"Bearer"}
    )

    if credentials is None:
        raise auth_error
    try:
        payload=jwt.decode(
            credentials.credentials,settings.key,
            algorithms=["HS256"],
            options={"require":["sub","exp","token_version"]},
        )
        user_id=int(payload["sub"])
        token_version=payload["token_version"]

        if type(token_version) is not int:
            raise auth_error

    except(jwt.InvalidTokenError,ValueError,TypeError):
        raise auth_error

    token_hash=await hash_token(credentials.credentials)

    if await database.get(RevokedToken,token_hash) is not None:
        raise auth_error 

    user=await database.get(User,user_id)
    if user is None or not user.is_active or user.token_version !=token_version:
        raise auth_error

    if not user.email_verified:
        raise HTTPException(
            status_code=403,
            detail="Verify your email before continuing"
        )

    return user      


#This creates the email verification token
async def create_email_verification_token(user_id:int, email:str)->str:
    expires_at=datetime.now(timezone.utc)+timedelta(minutes=30)

    payload={
        "sub":str(user_id),
        "email":email,
        "aud":"email-verification",
        "exp":expires_at
    }

    return jwt.encode(
        payload,
        settings.key,
        algorithm="HS256"
    )

#This creates the password reset token
async def create_password_reset_token(
        user_id:int,
        email:str,
        token_version:int,
)->str:
    expires_at=datetime.now(timezone.utc)+timedelta(minutes=30)

    payload={
        "sub":str(user_id),
        "email":email,
        "token_version":token_version,
        "aud":"password-reset",
        "exp":expires_at,
        "jti":uuid4().hex
    }

    return jwt.encode(
        payload,settings.key,algorithm="HS256"
    )