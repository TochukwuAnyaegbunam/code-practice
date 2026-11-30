from todo_api.constants.attachments import MAX_ATTACHMENT_BYTES

from .attachment_path import attachment_path
from .exceptions import AttachmentStorageError


def read_attachment_file(storage_key: str, expected_size: int) -> bytes:
    with attachment_path(storage_key).open("rb") as attachment_file:
        content = attachment_file.read(MAX_ATTACHMENT_BYTES + 1)

    if len(content) != expected_size or not 0 < len(content) <= MAX_ATTACHMENT_BYTES:
        raise AttachmentStorageError()

    return content
