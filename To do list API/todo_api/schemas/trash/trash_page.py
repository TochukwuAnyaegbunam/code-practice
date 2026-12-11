from pydantic import BaseModel, Field

from todo_api.enums.trash_resource_type import TrashResourceType

from .trash_item import TrashItem


class TrashPage(BaseModel):
    resource_type: TrashResourceType
    items: list[TrashItem]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)
