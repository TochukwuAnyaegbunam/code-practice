from pathlib import PureWindowsPath

from todo_api.constants.attachments import ALLOWED_ATTACHMENT_TYPES

from .exceptions import (
    InvalidAttachmentError,
    UnsupportedAttachmentTypeError,
)

def normalize_attachment_filename(filename: str | None) -> str:
    if not filename:
        raise InvalidAttachmentError("Provide a filename")

    name = PureWindowsPath(filename).name.strip()

    if not name or len(name) > 255:
        raise InvalidAttachmentError(
            "The filename must contain between 1 and 255 characters"
        )

    if any(
        ord(character) < 32
        or ord(character) == 127
        or character in '<>:"|?*'
        for character in name
    ):
        raise InvalidAttachmentError("The filename contains invalid characters")

    extension = PureWindowsPath(name).suffix.lower()

    if extension not in ALLOWED_ATTACHMENT_TYPES:
        raise UnsupportedAttachmentTypeError()

    return name