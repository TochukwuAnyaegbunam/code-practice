import os

from .attachment_path import attachment_path

def write_attachment_file(storage_key: str, content: bytes) -> None:
    path = attachment_path(storage_key)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("xb") as attachment_file:
        attachment_file.write(content)
        attachment_file.flush()
        os.fsync(attachment_file.fileno())