import os
import sqlite3

from app.core.config import DATABASE_PATH


def check_database():
    """
    Display database location and the structure of the courses table.

    This script is intended for development/debugging only.
    """

    print("DATABASE LOCATION:")
    print(os.path.abspath(DATABASE_PATH))

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        print("\nCOURSES TABLE STRUCTURE:")

        columns = connection.execute(
            "PRAGMA table_info(courses)"
        ).fetchall()

        for column in columns:
            print(column[1])

    finally:
        connection.close()


if __name__ == "__main__":
    check_database()