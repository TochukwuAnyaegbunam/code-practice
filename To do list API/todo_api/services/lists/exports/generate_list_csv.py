import csv
from io import StringIO
from zoneinfo import ZoneInfo

from .format_export_timestamp import format_export_timestamp
from .list_export_data import ListExportData
from .safe_csv_cell import safe_csv_cell


def generate_list_csv(data: ListExportData) -> bytes:
    export_timezone = ZoneInfo(data.timezone)

    with StringIO(newline="") as output:
        writer = csv.writer(output)

        writer.writerow(
            [
                "Task ID",
                "Parent Task ID",
                "Task Type",
                "Title",
                "Description",
                "Status",
                "Priority",
                "Assignee ID",
                "Assignee",
                "Creator ID",
                "Creator",
                "Labels",
                "Due Date",
                "Created At",
                "Updated At",
                "Timezone",
            ]
        )

        for task in data.tasks:
            values = [
                task.id,
                task.parent_task_id,
                (
                    "Subtask"
                    if task.parent_task_id is not None
                    else "Task"
                ),
                task.title,
                task.description,
                task.status,
                task.priority,
                task.assignee_id,
                task.assignee,
                task.creator_id,
                task.creator,
                "; ".join(task.labels),
                format_export_timestamp(
                    task.due_at,
                    export_timezone,
                ),
                format_export_timestamp(
                    task.created_at,
                    export_timezone,
                ),
                format_export_timestamp(
                    task.updated_at,
                    export_timezone,
                ),
                data.timezone,
            ]

            writer.writerow(
                [safe_csv_cell(value) for value in values]
            )

        return output.getvalue().encode("utf-8-sig")