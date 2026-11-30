from io import BytesIO
from pathlib import PureWindowsPath

from pypdf import PdfReader
from pypdf.errors import DependencyError, PyPdfError

from todo_api.constants.attachments import (
    ALLOWED_ATTACHMENT_TYPES,
    MAX_ATTACHMENT_BYTES,
)

from .exceptions import (
    AttachmentTooLargeError,
    InvalidAttachmentError,
    UnsupportedAttachmentTypeError,
)
from .validate_attachment_image import validate_attachment_image
from .validate_legacy_office import validate_legacy_office
from .validate_office_archive import validate_office_archive


def validate_attachment_content(filename: str, content: bytes) -> str:
    if len(content) > MAX_ATTACHMENT_BYTES:
        raise AttachmentTooLargeError()

    if not content:
        raise InvalidAttachmentError("Empty files are not allowed")

    extension = PureWindowsPath(filename).suffix.lower()
    content_type = ALLOWED_ATTACHMENT_TYPES.get(extension)

    if content_type is None:
        raise UnsupportedAttachmentTypeError()

    if extension in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        validate_attachment_image(content, extension)

    elif extension in {".docx", ".xlsx"}:
        validate_office_archive(content, extension)

    elif extension in {".doc", ".xls"}:
        validate_legacy_office(content, extension)

    elif extension == ".pdf":
        try:
            if not content.startswith(b"%PDF-"):
                raise ValueError("Missing PDF header")

            reader = PdfReader(BytesIO(content), strict=True)

            if not reader.is_encrypted:
                catalog = reader.trailer["/Root"].get_object()

                if catalog.get("/Type") != "/Catalog":
                    raise ValueError("Invalid PDF catalog")

        except (
            PyPdfError,
            DependencyError,
            OSError,
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            RecursionError,
        ) as error:
            raise InvalidAttachmentError(
                "The PDF is damaged or cannot be validated"
            ) from error

    elif extension == ".txt":
        encoding = (
            "utf-16"
            if content.startswith((b"\xff\xfe", b"\xfe\xff"))
            else "utf-8-sig"
        )

        try:
            text = content.decode(encoding)
        except UnicodeError as error:
            raise InvalidAttachmentError(
                "Text files must use UTF-8 or UTF-16 encoding"
            ) from error

        if not text or any(
            (ord(character) < 32 and character not in "\t\r\n")
            or ord(character) == 127
            for character in text
        ):
            raise InvalidAttachmentError(
                "The file contains invalid plain-text data"
            )

    return content_type