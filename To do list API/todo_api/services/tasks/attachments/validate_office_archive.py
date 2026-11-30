from io import BytesIO
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile
from zlib import error as ZlibError

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring

from todo_api.constants.attachments import (
    ALLOWED_ATTACHMENT_TYPES,
    MAX_ATTACHMENT_BYTES,
)

from .exceptions import InvalidAttachmentError


def validate_office_archive(content: bytes, extension: str) -> None:
    main_part, expected_root = {
        ".docx": ("word/document.xml", "document"),
        ".xlsx": ("xl/workbook.xml", "workbook"),
    }[extension]

    try:
        with ZipFile(BytesIO(content)) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]

            if len(entries) > 2000 or len(names) != len(set(names)):
                raise InvalidAttachmentError(
                    "The Office file contains too many or duplicate entries"
                )

            if sum(entry.file_size for entry in entries) > 50 * 1024 * 1024:
                raise InvalidAttachmentError(
                    "The expanded Office file exceeds the validation limit"
                )

            if any(
                entry.flag_bits & 1
                or entry.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                for entry in entries
            ):
                raise InvalidAttachmentError(
                    "The Office file uses unsupported encryption or compression"
                )

            manifest_name = "[Content_Types].xml"

            if main_part not in names or manifest_name not in names:
                raise InvalidAttachmentError(
                    "The file does not match its Office extension"
                )

            if (
                archive.getinfo(manifest_name).file_size > 512 * 1024
                or archive.getinfo(main_part).file_size > MAX_ATTACHMENT_BYTES
            ):
                raise InvalidAttachmentError(
                    "The Office XML exceeds the validation limit"
                )

            if archive.testzip() is not None:
                raise InvalidAttachmentError("The Office archive is damaged")

            manifest = fromstring(
                archive.read(manifest_name),
                forbid_dtd=True,
            )

            expected_type = (
                f"{ALLOWED_ATTACHMENT_TYPES[extension]}.main+xml"
            )

            matching_part = any(
                element.tag.rsplit("}", 1)[-1] == "Override"
                and element.get("PartName") == f"/{main_part}"
                and element.get("ContentType") == expected_type
                for element in manifest
            )

            if not matching_part:
                raise InvalidAttachmentError(
                    "The Office document type does not match its extension"
                )

            document = fromstring(
                archive.read(main_part),
                forbid_dtd=True,
            )

            if document.tag.rsplit("}", 1)[-1] != expected_root:
                raise InvalidAttachmentError("Invalid Office document root")

    except (
        BadZipFile,
        ParseError,
        DefusedXmlException,
        KeyError,
        OSError,
        RuntimeError,
        ValueError,
        ZlibError,
    ) as error:
        raise InvalidAttachmentError(
            "The Office file is damaged or cannot be validated"
        ) from error