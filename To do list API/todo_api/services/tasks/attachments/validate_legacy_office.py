from io import BytesIO

import olefile

from .exceptions import InvalidAttachmentError


def validate_legacy_office(content: bytes, extension: str) -> None:
    try:
        with olefile.OleFileIO(
            BytesIO(content),
            raise_defects=olefile.DEFECT_INCORRECT,
        ) as document:
            if extension == ".doc":
                if not document.exists("WordDocument"):
                    raise InvalidAttachmentError("Invalid Word document")

                header = document.openstream("WordDocument").read(2)

                if header != b"\xec\xa5":
                    raise InvalidAttachmentError("Invalid Word document")

            else:
                stream_name = next(
                    (
                        name
                        for name in ("Workbook", "Book")
                        if document.exists(name)
                    ),
                    None,
                )

                if stream_name is None:
                    raise InvalidAttachmentError("Invalid Excel workbook")

                header = document.openstream(stream_name).read(2)

                if header not in (
                    b"\x09\x08",
                    b"\x09\x04",
                    b"\x09\x02",
                    b"\x09\x00",
                ):
                    raise InvalidAttachmentError("Invalid Excel workbook")

    except (OSError, ValueError, IndexError) as error:
        raise InvalidAttachmentError(
            "The Word or Excel file is damaged or cannot be validated"
        ) from error