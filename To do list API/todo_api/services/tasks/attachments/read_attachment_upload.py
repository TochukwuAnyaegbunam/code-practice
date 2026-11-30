from asyncio import to_thread
from fastapi import UploadFile

from todo_api.constants.attachments import MAX_ATTACHMENT_BYTES

from .exceptions import AttachmentTooLargeError
from .normalize_attachment_filename import normalize_attachment_filename
from .validate_attachment_content import validate_attachment_content


async def read_attachment_upload(
    upload: UploadFile,
) -> tuple[str, str, bytes]:
    try:
        filename = normalize_attachment_filename(upload.filename)

        await upload.seek(0)
        content = await upload.read(MAX_ATTACHMENT_BYTES + 1)

        if len(content) > MAX_ATTACHMENT_BYTES:
            raise AttachmentTooLargeError()

        content_type = await to_thread(
            validate_attachment_content,
            filename,
            content,
        )

        return filename, content_type, content

    finally:
        await upload.close()