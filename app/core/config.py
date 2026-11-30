import os
from pathlib import Path

from dotenv import load_dotenv


# Get the main project directory.
BASE_DIR = Path(__file__).resolve().parents[2]

# Load environment variables from the .env file.
load_dotenv(BASE_DIR / ".env")


# Application configuration.
APP_NAME = os.getenv("APP_NAME", "Student Management API")

# Database configuration.
DATABASE_NAME = os.getenv("DATABASE_NAME", "students.db")
DATABASE_PATH = BASE_DIR / DATABASE_NAME