from pydantic import BaseModel, ConfigDict

from todo_api.enums.list_export_format import ListExportFormat


class ListExportQuery(BaseModel):
    format: ListExportFormat = ListExportFormat.CSV
    include_subtasks: bool = True

    model_config = ConfigDict(extra="forbid")