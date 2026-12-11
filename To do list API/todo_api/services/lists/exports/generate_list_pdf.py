from io import BytesIO
from zoneinfo import ZoneInfo

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from .draw_export_pdf_footer import draw_export_pdf_footer
from .escape_pdf_text import escape_pdf_text
from .format_export_timestamp import format_export_timestamp
from .list_export_data import ListExportData
from .register_export_pdf_font import (
    PDF_EXPORT_LOCK,
    register_export_pdf_font,
)


def generate_list_pdf(data: ListExportData) -> bytes:
    export_timezone = ZoneInfo(data.timezone)

    with PDF_EXPORT_LOCK, BytesIO() as output:
        font_name = register_export_pdf_font()

        body_style = ParagraphStyle(
            name="ExportBody",
            fontName=font_name,
            fontSize=9,
            leading=14,
            spaceAfter=5,
            splitLongWords=True,
        )

        title_style = ParagraphStyle(
            name="ExportTitle",
            parent=body_style,
            fontSize=18,
            leading=24,
            spaceAfter=12,
        )

        task_style = ParagraphStyle(
            name="ExportTask",
            parent=body_style,
            fontSize=11,
            leading=16,
            textColor=HexColor("#1E3A5F"),
            spaceBefore=10,
            spaceAfter=6,
            keepWithNext=True,
        )

        document = SimpleDocTemplate(
            output,
            pagesize=A4,
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=22 * mm,
            title=data.list_name,
            author="Task Management API",
        )

        exported_at = format_export_timestamp(
            data.exported_at,
            export_timezone,
        )

        list_details = (
            f"List ID: {data.list_id}\n"
            f"Archived: {'Yes' if data.archived else 'No'}\n"
            f"Tasks included: {len(data.tasks)}\n"
            f"Exported at: {exported_at}\n"
            f"Timezone: {data.timezone}"
        )

        story = [
            Paragraph(
                escape_pdf_text(data.list_name),
                title_style,
            ),
            Paragraph(
                escape_pdf_text(list_details),
                body_style,
            ),
            Spacer(1, 6 * mm),
        ]

        if not data.tasks:
            story.append(
                Paragraph(
                    "This list has no tasks to export.",
                    body_style,
                )
            )

        for task in data.tasks:
            task_type = (
                "Subtask"
                if task.parent_task_id is not None
                else "Task"
            )

            heading = (
                f"{task_type} #{task.id}: {task.title}"
            )

            story.append(
                Paragraph(
                    escape_pdf_text(heading),
                    task_style,
                )
            )

            details = [
                (
                    "Status and priority",
                    f"{task.status} / {task.priority}",
                ),
                (
                    "Assignee",
                    f"{task.assignee or 'Unavailable'} "
                    f"(ID: {task.assignee_id})",
                ),
                (
                    "Creator",
                    (
                        f"{task.creator or 'Unavailable'} "
                        f"(ID: {task.creator_id})"
                        if task.creator_id is not None
                        else "Deleted account"
                    ),
                ),
                (
                    "Labels",
                    ", ".join(task.labels) or "None",
                ),
                (
                    "Due date",
                    format_export_timestamp(
                        task.due_at,
                        export_timezone,
                    ) or "Not set",
                ),
                (
                    "Created at",
                    format_export_timestamp(
                        task.created_at,
                        export_timezone,
                    ),
                ),
                (
                    "Updated at",
                    format_export_timestamp(
                        task.updated_at,
                        export_timezone,
                    ),
                ),
            ]

            if task.parent_task_id is not None:
                details.insert(
                    0,
                    ("Parent task ID", task.parent_task_id),
                )

            for label, value in details:
                story.append(
                    Paragraph(
                        escape_pdf_text(f"{label}: {value}"),
                        body_style,
                    )
                )

            story.append(
                Paragraph(
                    escape_pdf_text(
                        "Description:\n"
                        + (
                            task.description
                            or "No description provided."
                        )
                    ),
                    body_style,
                )
            )

            story.append(Spacer(1, 4 * mm))

        document.build(
            story,
            onFirstPage=draw_export_pdf_footer,
            onLaterPages=draw_export_pdf_footer,
        )

        return output.getvalue()