from pydantic import Field

from .label_fields import LabelFields

class LabelCreate(LabelFields):
    team_id: int | None = Field(
        default=None,
        gt=0,
        strict=True,
    )