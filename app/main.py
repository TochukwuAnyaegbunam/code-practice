from fastapi import FastAPI

from app.core.config import APP_NAME
from app.database import create_table
from app.routers import students, courses


# Create the FastAPI application.
app = FastAPI(
    title=APP_NAME,
    description="API for managing students and courses.",
    version="1.0.0",
)


# Create the required database tables when the application starts.
create_table()


# Register the student and course routers.
app.include_router(students.router)
app.include_router(courses.router)


@app.get("/", tags=["Health"])
def home():
    """
    Confirm that the Student Management API is running.
    """
    return {
        "message": "Student Management API is running"
    }