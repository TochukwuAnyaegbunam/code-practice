from pydantic import BaseModel, Field


class StudentCreate(BaseModel):
    """
    Data required when creating or fully replacing a student.
    """

    name: str = Field(min_length=2, max_length=50)
    age: int = Field(gt=0, le=120)
    course_id: int = Field(gt=0)
    school: str = Field(min_length=2, max_length=100)


class StudentUpdate(BaseModel):
    """
    Fields that may be supplied when partially updating a student.

    Every field is optional because PATCH requests may update
    only one or a few fields.
    """

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=50,
    )

    age: int | None = Field(
        default=None,
        gt=0,
        le=120,
    )

    course_id: int | None = Field(
        default=None,
        gt=0,
    )

    school: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )