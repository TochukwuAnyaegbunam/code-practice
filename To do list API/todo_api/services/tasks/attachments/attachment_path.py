import re
from pathlib import Path

from todo_api.config import settings

def attachment_path(storage_key: str) -> Path:
    if re.fullmatch(r"[0-9a-f]{32}", storage_key) is None:
        raise ValueError("Invalid attachment storage key")

    directory = settings.attachment_upload_dir.resolve()
    path = (directory / storage_key).resolve()

    if path.parent != directory:
        raise ValueError("Attachment path is outside the storage directory")

    return path