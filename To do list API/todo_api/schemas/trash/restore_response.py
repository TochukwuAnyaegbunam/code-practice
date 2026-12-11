from pydantic import BaseModel

from todo_api.enums.trash_resource_type import TrashResourceType

from .restore_counts import RestoreCounts


class RestoreResponse(BaseModel):
    resource_type: TrashResourceType
    resource_id: int
    restored: RestoreCounts
