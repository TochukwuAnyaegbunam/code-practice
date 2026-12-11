import re
from xml.sax.saxutils import escape


def escape_pdf_text(value: object) -> str:
    if value is None:
        return ""

    text = str(value)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.expandtabs(4)

    text = re.sub(
        r"[\x00-\x08\x0b\x0c\x0e-\x1f"
        r"\ud800-\udfff\ufffe\uffff]",
        "",
        text,
    )

    return escape(text).replace("\n", "<br/>")