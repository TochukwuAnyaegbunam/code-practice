from pydantic import Field

from .bulk_task_selection import BulkTaskSelection

class BulkMoveTasks(BulkTaskSelection):
    list_id: int = Field(
        gt=0,
        strict=True,
    )