from datetime import date
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ListDateRangeQuery(BaseModel):
    date_from: date = Field(
        gt=date.min,
        lt=date.max,
    )
    date_to: date = Field(
        gt=date.min,
        lt=date.max,
    )

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if self.date_from > self.date_to:
            raise ValueError(
                "date_from must be on or before date_to"
            )

        return self