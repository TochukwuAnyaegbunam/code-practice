from dataclasses import dataclass

from .export_task_row import ExportTaskRow


@dataclass(frozen=True)
class ListExportData:
    list_id: int
    list_name: str
    archived: bool
    timezone: str
    exported_at: int
    tasks: tuple[ExportTaskRow, ...]