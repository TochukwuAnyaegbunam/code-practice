from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import SimpleDocTemplate


def draw_export_pdf_footer(
    canvas: Canvas,
    document: SimpleDocTemplate,
) -> None:
    canvas.saveState()

    try:
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(HexColor("#64748B"))

        canvas.drawRightString(
            document.pagesize[0] - document.rightMargin,
            12 * mm,
            f"Page {document.page}",
        )
    finally:
        canvas.restoreState()