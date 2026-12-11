from pathlib import Path
from threading import Lock

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


PDF_EXPORT_LOCK = Lock()


def register_export_pdf_font() -> str:
    font_name = "ListExportFont"

    if font_name in pdfmetrics.getRegisteredFontNames():
        return font_name

    font_path = (
        Path(__file__).resolve().parents[3]
        / "assets"
        / "fonts"
        / "DejaVuSans.ttf"
    )

    if not font_path.is_file():
        raise FileNotFoundError(
            f"The PDF export font is missing: {font_path}"
        )

    pdfmetrics.registerFont(
        TTFont(font_name, str(font_path))
    )

    return font_name