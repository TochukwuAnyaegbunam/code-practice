import logging
import re

from asyncio import to_thread
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.config import settings
from todo_api.models import User
from todo_api.services.audit import record_audit
from todo_api.services.users.exceptions import AvatarConflictError, AvatarStorageError, AvatarTooLargeError, InvalidAvatarError
from todo_api.services.transactions import commit_changes

logger=logging.getLogger(__name__)

MAX_AVATAR_BYTES=5*1024*1024
MAX_AVATAR_PIXELS=16_000_000

def _avatar_path(key:str)->Path:
    if re.fullmatch(r"[0-9a-f]{32}\.webp",key)is None:
        raise ValueError("Invalid avatar storage key")

    directory=settings.avatar_upload_dir.resolve()
    path=(directory/key).resolve()

    if path.parent!=directory:
        raise ValueError("Avatar path is outside the upload directory")

    return path

def _prepare_image(content:bytes)->bytes:
    try:
        with Image.open(
            BytesIO(content),
            formats=["JPEG","PNG","WEBP"],
        )as image:
            if(
                image.width*image.height>MAX_AVATAR_PIXELS or getattr(image,"n_frames",1)!=1
            ):
                raise InvalidAvatarError("Image is more than 16MP")
            image.load()

            prepared=ImageOps.exif_transpose(image)
            prepared.thumbnail((512,512),Image.Resampling.LANCZOS)
            prepared=prepared.convert("RGBA")
            prepared.info.clear()

            output=BytesIO()
            prepared.save(output,format="WEBP",quality=85)

            return output.getvalue()

    except(UnidentifiedImageError,OSError,ValueError,Image.DecompressionBombError)as error:
        raise InvalidAvatarError() from error

def _write_avatar(key:str,content:bytes)->None:
    path=_avatar_path(key)
    path.parent.mkdir(parents=True,exist_ok=True)

    with path.open("xb") as avatar_file:
        avatar_file.write(content)

def _remove_avatar_file(key:str)->None:
    try:
        _avatar_path(key).unlink(missing_ok=True)
    except(OSError,ValueError):
        logger.exception("Could not remove an unused avatar file")

def _purge_avatar_file(key: str) -> None:
    _avatar_path(key).unlink(missing_ok=True)


async def purge_stored_avatar(key: str) -> None:
    await to_thread(_purge_avatar_file, key)

#This is the profile picture upload service
async def upload_avatar(
        database:AsyncSession,
        current_user:User,
        content:bytes
)->None:
    if len(content)>MAX_AVATAR_BYTES:
        raise AvatarTooLargeError()

    if not content:
        raise InvalidAvatarError()

    prepared=await to_thread(_prepare_image,content)

    old_key=current_user.avatar_key
    new_key=f"{uuid4().hex}.webp"

    try:
        await to_thread(_write_avatar,new_key,prepared)
    except OSError as error:
        await to_thread(_remove_avatar_file,new_key)
        raise AvatarStorageError() from error

    previous_avatar=(
        User.avatar_key.is_(None)
        if old_key is None
        else User.avatar_key==old_key
    )

    statement=(update(User).where(
        User.id==current_user.id,
        previous_avatar,
    ).values(avatar_key=new_key))

    try:
        result=await database.execute(statement)

        if result.rowcount!=1:
            await database.rollback()
            raise AvatarConflictError()

        await commit_changes(database)
    except Exception:
        await to_thread(_remove_avatar_file,new_key)
        raise

    await database.refresh(current_user)

    if old_key:
        await to_thread(_remove_avatar_file,old_key)            

#This is the service for deleting your profile picture
async def delete_avatar(
    database: AsyncSession,
    current_user: User,
) -> None:
    old_key = current_user.avatar_key

    if old_key is None:
        return

    statement = (
        update(User).where(
            User.id == current_user.id,
            User.avatar_key == old_key,
        ).values(avatar_key=None)
    )

    try:
        result = await database.execute(statement)

        if result.rowcount != 1:
            raise AvatarConflictError()

        await record_audit(
            database,
            action="user.avatar_deleted",
            target_type="user",
            target_id=current_user.id,
            actor_id=current_user.id,
        )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise

    await database.refresh(current_user)

    await to_thread(_remove_avatar_file, old_key)                                                                                                                       
