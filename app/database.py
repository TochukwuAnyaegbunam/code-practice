import sqlite3

from app.core.config import DATABASE_PATH


def get_connection():
    """
    Create and configure a connection to the SQLite database.

    Returns:
        sqlite3.Connection: Configured SQLite database connection.
    """
    connection = sqlite3.connect(DATABASE_PATH)

    # Allow database rows to behave like dictionaries.
    connection.row_factory = sqlite3.Row

    # SQLite does not always enforce foreign keys automatically,
    # so foreign-key validation is explicitly enabled.
    connection.execute("PRAGMA foreign_keys = ON")

    return connection

def create_table():
    connection = get_connection()
    #students table creation
    #connection.execute('''
    #    CREATE TABLE IF NOT EXISTS students (
    #        id INTEGER PRIMARY KEY AUTOINCREMENT,
    #        name TEXT NOT NULL,
    #        age INTEGER NOT NULL,
    #        course_id INTEGER,
    #        school TEXT NOT NULL,
     #       FOREIGN KEY (course_id) REFERENCES courses(id) 
      #  )
    #''')

    #course table creation
    connection.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_name TEXT NOT NULL,
            description TEXT
        )
    ''')

    columns=connection.execute("PRAGMA table_info(students)").fetchall()

    column_names=[column["name"] for column in columns]

    if not column_names:
        connection.execute('''
            CREATE TABLE students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                course_id INTEGER,
                school TEXT NOT NULL,
                FOREIGN KEY (course_id) REFERENCES courses(id)

            )
        ''')

    elif "course_id" not in column_names:
        connection.execute('''
            INSERT OR IGNORE INTO courses (course_name)
            SELECT DISTINCT course
            FROM students
            WHERE course IS NOT NULL
        ''')

        connection.execute('''
            CREATE TABLE students_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                course_id INTEGER ,
                school TEXT NOT NULL,
                FOREIGN KEY (course_id) REFERENCES courses(id)
            )
            
        ''')

        connection.execute('''
            INSERT INTO students_new (id, name, age, course_id, school)
            SELECT students.id, students.name, students.age, courses.id , students.school
            FROM students 
            JOIN courses
            ON students.course = courses.course_name
        ''')

        connection.execute("DROP TABLE students")
        connection.execute("ALTER TABLE students_new RENAME TO students")



    connection.commit()
    connection.close()
