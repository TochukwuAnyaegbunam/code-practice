from fastapi import APIRouter, HTTPException, status

from app.database import get_connection
from app.schemas.course import CourseCreate


router = APIRouter(
    prefix="/courses",
    tags=["Courses"],
)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_course(course: CourseCreate):
    """
    Create a new course and return its generated database ID.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO courses (course_name, description)
            VALUES (?, ?)
            """,
            (
                course.course_name,
                course.description,
            ),
        )

        connection.commit()

        return {
            "message": "Course created successfully",
            "course_id": cursor.lastrowid,
        }

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    finally:
        connection.close()