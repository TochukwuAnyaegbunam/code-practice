# To do list API

The project folder is `To do list API`; the importable Python package is `todo_api`.

```text
code practice/
  .venv/
  alembic.ini
  migrations/
  To do list API/
    .env
    .env.example
    .gitignore
    requirements.txt
    run_api.py
    run_worker.py
    todo_api/
      main.py
      config.py
      database.py
      models/
      routers/
      schemas/
      services/
      workers/
      uploads/
      private_uploads/
```

## Run from code practice

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r ".\To do list API\requirements.txt"
```

Start the API:

```powershell
.\.venv\Scripts\python.exe ".\To do list API\run_api.py"
```

Start the worker in a separate terminal:

```powershell
.\.venv\Scripts\python.exe ".\To do list API\run_worker.py"
```

Swagger: http://127.0.0.1:8000/docs

## Migrations

The existing migrations and Alembic configuration remain in `code practice`.
Run these commands there:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
```

Settings read `.env` from this project folder. Relative SQLite database URLs
continue to resolve against `code practice`, preserving the existing database.
The database file and migration history have not been renamed.

For a fresh setup, copy `.env.example` to `.env` and supply your own values.
Environment files, uploaded files and private attachments are ignored by Git.

## VS Code

When `code practice` is open as the workspace, select **Task API** or
**Task notification worker** under Run and Debug. Package analysis paths,
the environment-file path and the existing virtual environment are configured
in the workspace's `.vscode` directory.
