from datetime import datetime, timezone

from pydantic import AwareDatetime, BaseModel, field_validator

from todo_api.enums.trash_resource_type import TrashResourceType


class TrashItem(BaseModel):
    resource_type: TrashResourceType
    id: int
    label: str
    deleted_at: AwareDatetime
    purge_after: AwareDatetime
    deleted_by_id: int | None
    deletion_batch_id: str
    retention_expired: bool
    team_id: int | None
    list_id: int | None
    task_id: int | None
    parent_task_id: int | None

    @field_validator("deleted_at", "purge_after", mode="before")
    @classmethod
    def convert_timestamp(cls, value: object) -> object:
        if isinstance(value, int):
            return datetime.fromtimestamp(value, timezone.utc)

        return value
