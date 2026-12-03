from typing import Self

from pydantic import Field, model_validator

from .label_fields import LabelColor, LabelFields, LabelName

class LabelUpdate(LabelFields):
    name: LabelName | None = None
    color: LabelColor | None = None
    version: int = Field(ge=0, strict=True)

    @model_validator(mode="after")
    def validate_changes(self) -> Self:
        editable_fields = {"name", "color"}
        supplied_fields = editable_fields & self.model_fields_set

        if not supplied_fields:
            raise ValueError("Provide a name or color to update")

        for field in supplied_fields:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")

        return self