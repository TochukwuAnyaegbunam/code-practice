from pydantic import BaseModel, Field


class CourseCreate(BaseModel):
    """
    Data required when creating a course.
    """

    course_name: str = Field(min_length=2, max_length=100)
    description: str | None = None