from io import BytesIO
from warnings import catch_warnings, simplefilter

from PIL import Image

from .exceptions import InvalidAttachmentError


def validate_attachment_image(content: bytes, extension: str) -> None:
    expected_format = {
        ".jpg": "JPEG",
        ".jpeg": "JPEG",
        ".png": "PNG",
        ".webp": "WEBP",
        ".gif": "GIF",
    }[extension]

    try:
        with catch_warnings():
            simplefilter("error", Image.DecompressionBombWarning)

            with Image.open(
                BytesIO(content),
                formats=[expected_format],
            ) as image:
                if image.width * image.height > 16_000_000:
                    raise InvalidAttachmentError(
                        "Images must not exceed 16 megapixels"
                    )

                image.verify()

            with Image.open(
                BytesIO(content),
                formats=[expected_format],
            ) as image:
                image.load()

    except (
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as error:
        raise InvalidAttachmentError(
            "The image is damaged or does not match its extension"
        ) from error