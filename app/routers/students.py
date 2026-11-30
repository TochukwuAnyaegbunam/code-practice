import sqlite3

from fastapi import APIRouter, HTTPException, status

from app.database import get_connection
from app.schemas.student import StudentCreate, StudentUpdate


router = APIRouter(
    prefix="/students",
    tags=["Students"],
)

@router.post("", status_code=status.HTTP_201_CREATED)
def create_student(student: StudentCreate):
    """
    Register a new student.

    The supplied course_id must reference an existing course.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO students (name, age, course_id, school)
            VALUES (?, ?, ?, ?)
            """,
            (
                student.name,
                student.age,
                student.course_id,
                student.school,
            ),
        )

        connection.commit()

        return {
            "message": "Student registered successfully",
            "student_id": cursor.lastrowid,
        }

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid course ID",
        )

    finally:
        connection.close()

@router.get("")
def get_students():
    """
    Retrieve all students from the database.

    Student information is joined with the courses table
    so the response contains the course name instead of
    only the course ID.
    """
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                students.id,
                students.name,
                students.age,
                courses.course_name,
                students.school
            FROM students
            INNER JOIN courses
                ON students.course_id = courses.id
            """
        )

        students = cursor.fetchall()

        # Convert SQLite Row objects into dictionaries
        # so FastAPI can return them as JSON.
        return [dict(student) for student in students]

    finally:
        connection.close()

@router.get("/{student_id}")
def get_student(student_id: int):
    """
    Retrieve a single student using their database ID.

    Raises:
        HTTPException: If the student does not exist.
    """
    connection = get_connection()

    try:
        student = connection.execute(
            """
            SELECT
                students.id,
                students.name,
                students.age,
                students.course_id,
                courses.course_name,
                students.school
            FROM students
            INNER JOIN courses
                ON students.course_id = courses.id
            WHERE students.id = ?
            """,
            (student_id,),
        ).fetchone()

        if student is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student not found",
            )

        return {
            "student": dict(student)
        }

    finally:
        connection.close()


@router.put("/{student_id}")
def update_student(
    student_id: int,
    student: StudentCreate,
):
    """
    Completely update an existing student.

    PUT requires all student fields to be supplied because
    it represents a complete replacement of the student's
    editable information.
    """
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            UPDATE students
            SET
                name = ?,
                age = ?,
                course_id = ?,
                school = ?
            WHERE id = ?
            """,
            (
                student.name,
                student.age,
                student.course_id,
                student.school,
                student_id,
            ),
        )

        connection.commit()

        # rowcount will be 0 when no student matched the ID.
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student not found",
            )

        return {
            "message": "Student updated successfully",
            "student_id": student_id,
        }

    except sqlite3.IntegrityError:
        # A foreign-key error occurs when course_id
        # does not reference an existing course.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid course ID",
        )

    finally:
        connection.close()


@router.delete(
    "/{student_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_student(student_id: int):
    """
    Delete a student using their database ID.

    Raises:
        HTTPException: If the student does not exist.
    """
    connection = get_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM students WHERE id = ?",
            (student_id,),
        )

        connection.commit()

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student not found",
            )

        # HTTP 204 responses intentionally contain no body.
        return None

    finally:
        connection.close()


@router.patch("/{student_id}")
def patch_student(
    student_id: int,
    student: StudentUpdate,
):
    """
    Partially update a student's information.

    Only fields included in the request are changed.
    Fields that were not supplied remain unchanged.
    """

    # exclude_unset=True means fields that were not supplied
    # in the request are excluded from the update.
    update_data = student.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update",
        )

    connection = get_connection()

    try:
        # Confirm that the requested student exists before
        # attempting to update their information.
        existing_student = connection.execute(
            "SELECT * FROM students WHERE id = ?",
            (student_id,),
        ).fetchone()

        if existing_student is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student not found",
            )

        allowed_fields = {
            "name",
            "age",
            "course_id",
            "school",
        }

        for field, value in update_data.items():

            # Prevent database fields from explicitly being
            # replaced with NULL.
            if value is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"{field} cannot be null",
                )

            # Only approved student columns are allowed
            # to appear in the dynamically generated SQL.
            if field not in allowed_fields:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid field: {field}",
                )

            connection.execute(
                f"""
                UPDATE students
                SET {field} = ?
                WHERE id = ?
                """,
                (value, student_id),
            )

        connection.commit()

        return {
            "message": "Student information updated successfully",
            "student_id": student_id,
            "updated_fields": update_data,
        }

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid course ID",
        )

    finally:
        connection.close()

