# Task Management API

A FastAPI backend for managing personal and team work. Tasks live in lists with owner, editor and viewer access. The API covers assignment, subtasks, comments, mentions, attachments, reminders, reporting and list exports, with activity logs and a separate audit trail for permission changes and deletions.

The application runs as two processes: an HTTP API and a background worker. SQLite stores application data, notification jobs and cleanup jobs. Uploaded files are stored on disk.

## Contents

- [Features](#features)
- [Technology](#technology)
- [Project layout](#project-layout)
- [Local setup](#local-setup)
- [Configuration](#configuration)
- [Authentication and accounts](#authentication-and-accounts)
- [Access rules](#access-rules)
- [Working with tasks](#working-with-tasks)
- [Search, sorting and pagination](#search-sorting-and-pagination)
- [Summaries](#summaries)
- [Comments and attachments](#comments-and-attachments)
- [Invitations and notifications](#invitations-and-notifications)
- [Deletion, restoration and retention](#deletion-restoration-and-retention)
- [CSV and PDF exports](#csv-and-pdf-exports)
- [Endpoint reference](#endpoint-reference)
- [Errors and concurrent changes](#errors-and-concurrent-changes)
- [Database changes](#database-changes)
- [Verification](#verification)
- [Operations and deployment](#operations-and-deployment)
- [Troubleshooting](#troubleshooting)

## Features

| Area | Supported behaviour |
| --- | --- |
| Accounts | Registration, email verification, login, persistent logout revocation, password change and reset, deactivation, reactivation and permanent account deletion |
| Profiles | Display name, avatar upload/removal, IANA timezone and email/in-app/reminder preferences |
| Teams | Creation, membership management, invitations and ownership transfer |
| Lists | Personal and team lists, renaming, archiving, unarchiving, role management and ownership transfer |
| Tasks | Creation, editing, assignment, ownership transfer, list movement, priority, timestamps and controlled status transitions |
| Organisation | One level of subtasks, reusable personal/team labels and ordering within a list |
| Bulk actions | Resolve or move selected tasks in one transaction |
| Collaboration | Comments, explicit user mentions, private attachments and authenticated downloads |
| Notifications | Email and in-app delivery for invitations, assignments, updates, completion and mentions; due, overdue and custom reminders |
| Reporting | Task filters, partial title search, sorting, pagination, current list summaries and date-range status summaries |
| History | Permission-protected list/task activity and admin-only durable audit records |
| Retention | Trash, restoration and automatic permanent purge after a default 30-day retention period |
| Export | CSV and PDF downloads, including optional subtasks and dates in the requesting user's timezone |

## Technology

- **FastAPI and Uvicorn** for HTTP routing, dependency injection and OpenAPI documentation.
- **SQLAlchemy async sessions and aiosqlite** for database access; **Alembic** for migrations.
- **Pydantic and pydantic-settings** for request validation and configuration.
- **pwdlib with Argon2** for password hashing; **PyJWT** for signed tokens.
- **Python SMTP support** for email delivery over implicit TLS.
- **Pillow, pypdf, olefile and defusedxml** for upload processing and file validation.
- **ReportLab** for PDF export; Python's **csv** module for CSV export.
- A database-backed worker for notifications, invitations, file cleanup and retention purging. The current worker does not require Redis or Celery.

See [requirements.txt](<To do list API/requirements.txt>) for the dependency list. The database configuration and several queries use SQLite-specific behaviour; changing the database URL alone is not a supported database migration.

## Project layout

The Python package is named `todo_api`. Its containing directory is named `To do list API` and contains spaces; quote that directory in shell commands.

```text
code practice/                         # Repository/workspace root
├── README.md
├── .venv/                             # Local virtual environment
├── alembic.ini
├── migrations/
│   ├── env.py
│   └── versions/
├── tdl.db                             # Local database; not committed
└── To do list API/
    ├── requirements.txt
    ├── .env                           # Local configuration; not committed
    ├── .env.example
    ├── run_api.py
    ├── run_worker.py
    └── todo_api/
        ├── main.py
        ├── config.py
        ├── database.py
        ├── authentication.py
        ├── assets/fonts/              # PDF font and its licence
        ├── constants/
        ├── enums/
        ├── models/                    # Database models
        ├── schemas/                   # Request and response models by domain
        ├── routers/                   # Individual endpoint modules by domain
        ├── services/                  # Business rules, permissions and transactions
        ├── workers/
        ├── uploads/avatars/           # Public avatar storage
        └── private_uploads/
            └── task_attachments/      # Authenticated attachment storage
```

Routers handle HTTP input and responses. Services handle business rules and persistence. Shared permission filters are reused across normal reads, mutations, exports and background delivery. Models are separated into individual modules; package `__init__.py` files connect the modules.

Alembic configuration and migration history currently live **one directory above the application folder**. A checkout or deployment must include those files as well as `To do list API/`. Copying only the application folder is not a complete setup.

## Local setup

The commands below use Windows PowerShell and run from **`code practice`**, the directory containing `alembic.ini` and `To do list API/`.

### 1. Create the virtual environment and install dependencies

Use Python 3.11 or newer; the source uses features such as `StrEnum` and `typing.Self`. Install a Python version supported by the listed dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r ".\To do list API\requirements.txt"
```

If the virtual environment already exists, skip its creation. Calling its interpreter directly avoids activating a different environment by mistake.

Optional activation:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 2. Configure the application

For a new checkout, copy the example file. Keep an existing `.env` if the application is already configured.

```powershell
Copy-Item -LiteralPath ".\To do list API\.env.example" -Destination ".\To do list API\.env"
```

Fill in the values described under [Configuration](#configuration), particularly the signing key and SMTP credentials.

### 3. Apply migrations

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
```

The API does not create or update tables at startup. Apply migrations before starting either process. `alembic check` compares the database schema with model metadata; it does not run application tests.

### 4. Start the API

```powershell
.\.venv\Scripts\python.exe ".\To do list API\run_api.py"
```

The development launcher binds to `127.0.0.1:8000` and enables reload.

| Address | Purpose |
| --- | --- |
| [http://127.0.0.1:8000/](http://127.0.0.1:8000/) | Basic application response |
| [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Swagger UI |
| [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc) | ReDoc documentation |
| [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json) | OpenAPI schema |

The root response confirms that the API is responding; it is not a database, SMTP or worker readiness check.

### 5. Start the worker

Open a second terminal in `code practice`:

```powershell
.\.venv\Scripts\python.exe ".\To do list API\run_worker.py"
```

Keep both terminals running. The worker processes queued notification and invitation delivery, old avatar/attachment cleanup and expired trash. Verification and password-reset emails are sent by their account services rather than this queue.

Use `Ctrl+C` to stop either process. Restart the worker after changing its code or configuration; it does not use the API launcher's reload mechanism.

### 6. Check the PDF font

PDF export requires these committed assets:

```text
todo_api/assets/fonts/DejaVuSans.ttf
todo_api/assets/fonts/LICENSE
```

The font path is resolved from the application source, not the terminal's working directory. Its licence is included beside the font. Font coverage does not include every script or emoji.

## Configuration

Settings are defined in [todo_api/config.py](<To do list API/todo_api/config.py>). The application reads `.env` from **`To do list API/.env`**, independently of the current working directory. Environment variables can override the file. Names are case-insensitive, but spelling must match the setting name.

Example local configuration; replace the placeholders before starting:

```dotenv
DATABASE_URL=sqlite:///./tdl.db
KEY=replace-with-a-long-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=30

SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USERNAME=your-address@gmail.com
SMTP_PASSWORD=your-generated-app-password
API_BASE_URL=http://127.0.0.1:8000

SOFT_DELETE_RETENTION_DAYS=30
RETENTION_PURGE_INTERVAL_SECONDS=60
RETENTION_PURGE_BATCH_SIZE=25

INVITATION_EXPIRE_HOURS=168
INVITATION_DELIVERY_LEASE_SECONDS=120
INVITATION_DELIVERY_MAX_ATTEMPTS=5
INVITATION_RESPONSE_URL=http://localhost:3000/invitations/respond
```

Generate a signing key locally:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Keep the same key across the API and worker. Replacing it invalidates previously signed tokens.

| Setting | Default / requirement | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | Required | Use a synchronous SQLite URL such as `sqlite:///./tdl.db`; the async layer selects `sqlite+aiosqlite` internally |
| `KEY` | Required | Token-signing secret |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access-token lifetime |
| `SMTP_HOST` | `smtp.gmail.com` | Mail server hostname |
| `SMTP_PORT` | Code default: `587`; set `465` for the current Gmail sender | The sender uses `SMTP_SSL`, not STARTTLS |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | Required | Sender account and SMTP credentials; Gmail uses an app password |
| `API_BASE_URL` | `http://127.0.0.1:8000` | Base URL used in account email links and avatar URLs |
| `AVATAR_UPLOAD_DIR` | `todo_api/uploads/avatars` | Public avatar directory |
| `ATTACHMENT_UPLOAD_DIR` | `todo_api/private_uploads/task_attachments` | Private attachment directory; must stay outside the public avatar directory |
| `SOFT_DELETE_RETENTION_DAYS` | `30`; greater than zero | Retention used when a resource is soft-deleted |
| `RETENTION_PURGE_INTERVAL_SECONDS` | `60`; at least `1` | Interval between purge scans when a batch is not full |
| `RETENTION_PURGE_BATCH_SIZE` | `25`; range `1–100` | Maximum purge operations in one worker batch |
| `INVITATION_EXPIRE_HOURS` | `168` | Invitation lifetime, seven days by default |
| `INVITATION_DELIVERY_LEASE_SECONDS` | `120`; at least `60` | Invitation job ownership lease |
| `INVITATION_DELIVERY_MAX_ATTEMPTS` | `5` | Invitation delivery retry limit |
| `INVITATION_RESPONSE_URL` | `http://127.0.0.1:8000/invitations/respond` | Browser destination for emailed invitations; set it to the frontend's response page |

A relative SQLite path is resolved against **`code practice`**, not against the application folder. With the example URL, API, worker and migrations all use `code practice/tdl.db`. Prefer absolute paths for storage overrides in a deployed environment.

The API does not serve an invitation response page at the default URL. The frontend must read the emailed token, authenticate the invited user and call the accept or decline endpoint. See [Invitations and notifications](#invitations-and-notifications).

## Authentication and accounts

### Registration and login

Register with `POST /users/`:

```json
{
  "username": "review_user",
  "email": "reviewer@example.com",
  "password": "replace-with-your-own-password"
}
```

Usernames currently require 8–20 characters; passwords require at least eight. Open the verification email and follow its token link. Verification tokens expire after 30 minutes.

Then send JSON to `POST /users/login`:

```json
{
  "username": "review_user",
  "password": "replace-with-your-own-password"
}
```

Use the returned `access_token` on protected requests:

```http
Authorization: Bearer <access_token>
```

In Swagger, select **Authorize** and paste the token itself into the HTTP Bearer field. Login uses a JSON body, not an OAuth2 form. `GET /users/me` returns the authenticated profile.

Logout persists the current token's hash in the revocation table. That token remains invalid after a server restart. Password changes and resets increment the user's token version, invalidating older access tokens. Deactivated accounts cannot use protected endpoints; reactivation requires credentials and a new login.

### Password reset

1. Send the email address to `POST /users/forgot-password`.
2. Read the token from the reset email.
3. Submit the token and a new password to `POST /users/reset-password`.

```json
{
  "token": "token-from-the-reset-email",
  "new_password": "replace-with-a-new-password"
}
```

Reset tokens expire after 30 minutes. The email currently contains a `/users/reset-password?token=...` link, but the API exposes **POST**, not a GET browser form, at that path. The frontend needs to collect the new password and submit the JSON request. Clicking the link alone does not reset the password.

### Profile preferences

`PATCH /users/me` accepts partial updates:

```json
{
  "display_name": "Ada",
  "timezone": "Africa/Lagos",
  "email_notifications": true,
  "in_app_notifications": true,
  "task_reminders": true
}
```

Omitted fields retain their current values. `display_name` may be cleared with `null`; timezone and notification flags cannot be explicitly set to `null`. Timezones must be valid IANA names, such as `Africa/Lagos` or `UTC`.

New accounts currently default to `UTC` with all three notification flags disabled. Enable the required channels and reminders before testing delivery. Verification and password-reset emails are account actions, not preference-controlled task notifications.

### Account deletion

`DELETE /users/me` requires the current password. Account deletion is permanent and is separate from the 30-day resource trash policy. Shared list/team ownership and shared task ownership/assignment must be transferred or reassigned first; otherwise deletion is blocked. The service handles personal-data cleanup and queues stored-file cleanup while retaining durable audit records.

There is no public registration field or HTTP endpoint for granting administrator privileges. Administrative access is represented by `User.is_admin` and must be provisioned through a trusted operational process.

## Access rules

Personal lists are visible to their owner and explicitly added members. Team members can view their team's lists by default. Editor access is granted explicitly; team membership alone does not grant editing rights.

| List operation | Owner | Editor | Viewer |
| --- | --- | --- | --- |
| Read list/tasks, summaries, activity and exports | Yes | Yes | Yes |
| Read comments and list/download attachments | Yes | Yes | Yes |
| Create/edit tasks, assign tasks and update status | Yes | Yes | No |
| Add comments and upload attachments | Yes | Yes | No |
| Rename, archive/unarchive or delete the list | Yes | No | No |
| Grant/remove roles and transfer list ownership | Yes | No | No |

Comment and attachment modification/deletion also apply author/uploader and management checks. Visibility does not grant permission to edit someone else's comment. System administrators have additional permissions; they still do not access soft-deleted resources through normal live-resource endpoints. Audit endpoints are administrator-only.

Additional rules:

- Team ownership is separate from list ownership. Team management belongs to the team owner or an administrator.
- The list owner is changed through ownership transfer, not by granting an `owner` membership role. Role updates accept only `editor` or `viewer`.
- Assignees must be active, verified and eligible for the destination list. Personal lists support assignment to their members too.
- A task's `creator_id` records who created it; `owner_id` controls its ownership; `user_id` is the current assignee. Transferring ownership does not rewrite the creator.
- Inaccessible lists and tasks generally return `404` to avoid exposing their existence. A visible resource with an insufficient management role can return `403`.
- Archived lists remain readable and exportable, but normal task changes are blocked and reminders pause. Unarchiving resumes relevant future reminders.

## Working with tasks

Create a list with `POST /lists/`:

```json
{
  "name": "Release planning",
  "team_id": null
}
```

Use a team ID for a team list when the caller has permission to create one. Create a task with `POST /tasks/`, using the returned list ID:

```json
{
  "Name": "Review API changes",
  "Description": "Check the request examples before frontend integration.",
  "priority": "high",
  "list_id": 1,
  "due_at": "2027-01-15T17:00:00+01:00",
  "reminder_at": null,
  "due_reminder_minutes": 30,
  "overdue_reminder_minutes": 30
}
```

The current contract uses **`Name`**, **`Description`** and **`Status`** with those exact capital letters. Task names require 10–20 characters. Priorities are `low`, `medium`, `high` and `urgent`; the default is `medium`. Use future dates when testing reminders.

Date/time inputs require an explicit offset or `Z`. Task timestamps are stored as Unix seconds and returned as timezone-aware datetimes. The profile timezone is used for local-date filters, date-range summaries and exports; token expiry remains based on UTC.

### Status transitions

Tasks start as `pending`. Allowed transitions are:

| Current status | Allowed next statuses |
| --- | --- |
| `pending` | `in_progress`, `postponed` |
| `in_progress` | `resolved`, `postponed` |
| `resolved` | `pending` |
| `postponed` | `pending`, `in_progress` |

For example, `PATCH /tasks/1/status` accepts:

```json
{
  "Status": "in_progress"
}
```

Reopening a resolved task means setting it back to `pending`. Disallowed transitions return `409`. Task creation and status changes record status history for date-range reporting.

### Subtasks, labels and ordering

Subtasks use `POST /tasks/{parent_task_id}/subtasks`. Only one nesting level is supported. Parent movement and deletion handle the task family together, with assignment and destination-list eligibility checked.

Labels belong to a personal or team scope and can be reused across lists in that scope. Create labels through `/labels/`, then attach or remove them through a task's `/labels` endpoints. Scope checks also run during moves, assignment and ownership changes.

`PATCH /tasks/{task_id}/order` accepts a sibling task ID:

```json
{
  "before_task_id": 15
}
```

Use `null` to place the task at the end of its ordering group. Parent tasks and each parent's subtasks have their own groups; the target must be a valid sibling in the same list.

### Bulk operations

`PATCH /tasks/bulk/resolve` accepts `{"task_ids": [1, 2]}`. `PATCH /tasks/bulk/move` accepts `{"task_ids": [1, 2], "list_id": 3}`.

Both are all-or-nothing transactions. Select 1–100 distinct task IDs. Selecting both a parent and its subtask is rejected. Permissions, status transitions and destination scope rules still apply; bulk endpoints do not bypass the single-task business rules.

## Search, sorting and pagination

Use `GET /tasks/search` to combine filters. Results include accessible subtasks and exclude soft-deleted records.

| Parameter | Meaning |
| --- | --- |
| `list_id` | Restrict to one visible list |
| `title` | Case-insensitive partial match against `Name` |
| `status` | `pending`, `in_progress`, `resolved` or `postponed` |
| `assignee_id`, `creator_id` | Filter by user ID |
| `priority` | `low`, `medium`, `high` or `urgent` |
| `label_id` | Filter by an attached label |
| `due_date` | One local calendar date, interpreted in the requesting user's timezone |
| `due_from`, `due_to` | Timezone-aware range: inclusive start, exclusive end |
| `include_archived` | Include archived lists; default `false` |
| `sort_by` | `created_at`, `updated_at`, `due_at`, `priority`, `title` or `position` |
| `sort_order` | `asc` or `desc`; default `desc` |
| `limit`, `offset` | Default `20` and `0`; maximum limit `100` |

The default sort field is `created_at`. Sorting by `position` requires `list_id`. Do not combine `due_date` with `due_from` or `due_to`.

Example:

```http
GET /tasks/search?list_id=1&status=in_progress&priority=high&title=review&sort_by=due_at&sort_order=asc&limit=20&offset=0
Authorization: Bearer <access_token>
```

Search responses contain `items`, `total`, `limit` and `offset`. Follow the individual response schemas for other collection endpoints; not every collection uses the same response shape.

## Summaries

`GET /lists/{list_id}/summary` returns current counts for total, pending, in-progress, resolved, postponed and overdue tasks. Parent tasks and subtasks are counted. Overdue is an additional condition and overlaps the unfinished-status counts; do not add it to the status counts to calculate the total.

`GET /lists/{list_id}/summary/range?date_from=2027-01-01&date_to=2027-01-07` uses recorded status history. Both calendar dates are included, interpreted in the requesting user's timezone.

The date-range summary counts distinct tasks that entered each status during the period. A task that entered multiple statuses can appear in multiple counts; `total` counts distinct tasks with matching history. This is different from a snapshot of the list's current statuses. History is scoped to the list recorded at the event, and soft-deleted tasks are excluded from these live summaries.

## Comments and attachments

### Comments and mentions

List owners and editors can comment. Send a body and explicit mentioned-user IDs to `POST /tasks/{task_id}/comments`:

```json
{
  "body": "@review_user please check the draft.",
  "mentioned_user_ids": [2]
}
```

Mentioned users must have access to the task. The frontend should submit `mentioned_user_ids`; typing an `@username` in the body alone does not select a recipient. Comments allow up to 5,000 characters and 20 mention entries. Comment updates include the current `version` to guard against stale edits.

### File attachments

Upload with multipart form data to `POST /tasks/{task_id}/attachments`. Use the file field shown in Swagger. Do not send the file as JSON or manually set a multipart boundary.

| Limit | Value |
| --- | --- |
| File size | 10 MiB per file (`10 × 1024 × 1024` bytes) |
| Active attachments | 10 per task |
| Images | `.jpg`, `.jpeg`, `.png`, `.webp`, `.gif` |
| Documents | `.pdf`, `.doc`, `.docx` |
| Spreadsheets | `.xls`, `.xlsx` |
| Text | `.txt` |

Validation checks supported names and file content. Uploads require task-editing permission. Listing and downloading require task visibility; deletion also applies uploader/management rules.

Attachments are private. Use the authenticated download endpoint instead of constructing a filesystem or static-media URL. Avatars are separate: they are served under `/media/avatars/` and have a 5 MiB upload limit.

## Invitations and notifications

Team owners, list owners and administrators can create invitations within their permission scope. Invitations support listing, resending, revoking, acceptance and decline. The invited user must authenticate with the matching verified email address before acceptance. New recipients can register and verify their invited address first. Team-list invitations require an eligible existing team member.

The worker delivers invitation jobs and checks that the invitation is still pending, unexpired and current. Resending changes the invitation version, so stale delivery jobs and tokens cannot be used as the current invitation.

The frontend invitation page should read the token from `INVITATION_RESPONSE_URL?token=...` and call `POST /invitations/accept` or `POST /invitations/decline` with a JSON token body and the user's Bearer token. No HTML invitation response page is included in this backend.

In-app notifications have read/unread state. Use `/notifications/unread-count`, `/{notification_id}/read` and `/read-all` for badge counts and marking notifications read. Delivery is asynchronous, not a WebSocket stream; the frontend can fetch notifications and unread counts.

### Reminder timing

- `due_reminder_minutes`: minutes **before** `due_at`; default `30`.
- `overdue_reminder_minutes`: minutes **after** `due_at`; default `30`.
- `reminder_at`: an optional specific reminder time.

An overdue reminder cannot occur before the deadline. Changing a schedule invalidates old schedule jobs. Resolved tasks, inaccessible or deleted resources, disabled channels and deactivated accounts are checked again before delivery. Archiving a list pauses reminders; unarchiving schedules relevant future reminders rather than replaying every missed one.

Email and in-app preferences are checked during delivery. Unknown email recipients can receive an invitation before registering; known recipients' channel preferences are respected. Queued jobs, leases and retry state survive process restarts. Email delivery is not guaranteed to be exactly once: a crash after SMTP acceptance but before recording completion can cause a retry.

## Deletion, restoration and retention

Tasks, lists, teams, comments and task attachments use soft deletion. Normal deletion records deletion metadata and hides the resource from live reads and changes. Deleting a container also marks the relevant child resources; files remain retained while their attachment metadata is retained.

The default retention is **30 days**. A resource's stored `purge_after` determines its deadline. Changing the configured retention affects subsequent soft deletions, not deadlines already recorded.

### Trash and restoration

Use the `/trash` endpoints to list deleted resources and restore them before their deadline. Trash access uses current permissions. Restoration checks the parent scope, current assignee eligibility, attachment availability and attachment-count limits.

For task, list and team restoration, an optional body can provide an eligible replacement assignee:

```json
{
  "fallback_assignee_id": 2
}
```

Restoring a deletion batch does not automatically restore children that were deleted independently in an earlier batch. Restoring a trashed list also preserves its archived state. The two similarly named routes have different purposes:

- `POST /lists/{list_id}/restore` **unarchives** an existing list.
- `POST /trash/lists/{list_id}/restore` restores a **soft-deleted** list.

### Permanent purge

The worker scans expired trash every 60 seconds by default and purges up to 25 records per batch. A full batch allows further work on the next iteration. Purging proceeds child-first and waits if any dependent resource is still retained. Consequently, 30 days is the earliest eligibility point, not a promise that every container disappears at that exact second.

Purge removes associated operational records and queues attachment files for physical cleanup. Durable audit records remain. The worker also verifies the SQLite schema supports stable task/team IDs before purging, so apply migrations before starting it.

Restoration after the retention deadline returns `410` while the record is still present; after permanent purge, the record is not found. Expired work is picked up after a worker restart. Stopping the worker stops automatic purging and file cleanup.

## CSV and PDF exports

List owners, editors and viewers can download:

```http
GET /lists/1/export?format=csv&include_subtasks=true
GET /lists/1/export?format=pdf&include_subtasks=true
```

The default format is `csv`; subtasks are included by default. Exports include all selected live tasks rather than one page of search results, and preserve parent/subtask ordering. Accessible archived lists can also be exported.

Exported fields include task and parent IDs, title, description, status, priority, assignee, creator, labels, due date and creation/update timestamps. Dates use the requesting user's timezone. Files do not contain comment bodies or attachment contents.

| Format | Content type | Behaviour |
| --- | --- | --- |
| CSV | `text/csv; charset=utf-8` | UTF-8 with BOM, proper field quoting and spreadsheet-formula protection |
| PDF | `application/pdf` | Embedded font, wrapped descriptions, page breaks and page numbers |

Downloads use `Content-Disposition: attachment` with names such as `list-1.csv`. Empty lists produce CSV headers or a PDF empty-list message. Generation uses in-memory bytes and runs outside the async event loop.

For a frontend download, send the Bearer token with the request, read the response as a Blob and save it. A plain link cannot attach a custom Authorization header. If the frontend is served from a different origin, configure CORS and expose `Content-Disposition` before relying on that header; CORS middleware is not currently configured in the application.

## Endpoint reference

Paths below include their router prefixes. Most resource endpoints require a verified, active account and a Bearer token. Swagger/OpenAPI is the detailed contract for request bodies, query parameters and response models.

### Accounts and profiles

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/users/` | Register |
| POST | `/users/login` | Log in |
| GET | `/users/verify-email` | Verify an emailed token |
| POST | `/users/resend-verification` | Resend verification using credentials |
| POST | `/users/logout` | Revoke the current access token |
| GET / PATCH | `/users/me` | Read/update the authenticated profile |
| PUT / DELETE | `/users/me/avatar` | Upload/remove an avatar |
| POST | `/users/change-password` | Change password |
| POST | `/users/forgot-password` | Request a reset email |
| POST | `/users/reset-password` | Confirm a password reset |
| POST | `/users/me/deactivate` | Deactivate the account |
| POST | `/users/reactivate` | Reactivate using credentials |
| DELETE | `/users/me` | Permanently delete the account |

### Teams and lists

| Method | Path | Purpose |
| --- | --- | --- |
| POST / GET | `/teams/` | Create/list teams |
| DELETE | `/teams/{team_id}` | Soft-delete a team |
| POST / GET | `/teams/{team_id}/members` | Add/list members |
| DELETE | `/teams/{team_id}/members/{user_id}` | Remove a member |
| PUT | `/teams/{team_id}/ownership` | Transfer team ownership |
| POST / GET | `/teams/{team_id}/invitations` | Create/list team invitations |
| POST / GET | `/lists/` | Create/list accessible lists |
| GET / PATCH / DELETE | `/lists/{list_id}` | Read/rename/soft-delete a list |
| POST | `/lists/{list_id}/archive` | Archive a list |
| POST | `/lists/{list_id}/restore` | Unarchive a list |
| PUT / DELETE | `/lists/{list_id}/members/{user_id}` | Grant/change/remove explicit access |
| PATCH | `/lists/{list_id}/owner` | Transfer list ownership |
| POST / GET | `/lists/{list_id}/invitations` | Create/list list invitations |
| GET | `/lists/{list_id}/summary` | Current task counts |
| GET | `/lists/{list_id}/summary/range` | Status-history counts over dates |
| GET | `/lists/{list_id}/activity` | List activity |
| GET | `/lists/{list_id}/export` | CSV/PDF download |

### Tasks and collaboration

| Method | Path | Purpose |
| --- | --- | --- |
| POST / GET | `/tasks/` | Create/list tasks |
| GET | `/tasks/search` | Filter, search, sort and paginate |
| GET / PUT / DELETE | `/tasks/{task_id}` | Read/update/soft-delete a task |
| PUT | `/tasks/{task_id}/assignment` | Assign a task |
| PATCH | `/tasks/{task_id}/status` | Transition task status |
| PUT | `/tasks/{task_id}/ownership` | Transfer task ownership |
| PUT | `/tasks/{task_id}/list` | Move a task between lists or out of a list |
| PATCH | `/tasks/{task_id}/order` | Reorder a task |
| PATCH | `/tasks/bulk/resolve` | Resolve a selection atomically |
| PATCH | `/tasks/bulk/move` | Move a selection atomically |
| POST / GET | `/tasks/{parent_task_id}/subtasks` | Create/list subtasks |
| POST / GET | `/tasks/{task_id}/comments` | Create/list comments |
| GET / PUT / DELETE | `/tasks/{task_id}/comments/{comment_id}` | Read/update/soft-delete a comment |
| POST / GET | `/tasks/{task_id}/attachments` | Upload/list attachments |
| GET | `/tasks/{task_id}/attachments/{attachment_id}/download` | Authenticated file download |
| DELETE | `/tasks/{task_id}/attachments/{attachment_id}` | Soft-delete an attachment |
| GET | `/tasks/{task_id}/labels` | List attached labels |
| PUT / DELETE | `/tasks/{task_id}/labels/{label_id}` | Attach/remove a label |
| GET | `/tasks/{task_id}/activity` | Task activity |
| POST / GET | `/labels/` | Create/list labels |
| PATCH / DELETE | `/labels/{label_id}` | Update/delete a label |

### Invitations, notifications, audit and trash

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/invitations/` | List invitations within the caller's scope |
| POST | `/invitations/accept` | Accept using an emailed token |
| POST | `/invitations/decline` | Decline using an emailed token |
| POST | `/invitations/{invitation_id}/accept` | Accept by ID |
| POST | `/invitations/{invitation_id}/decline` | Decline by ID |
| POST | `/invitations/{invitation_id}/resend` | Resend an invitation |
| POST | `/invitations/{invitation_id}/revoke` | Revoke an invitation |
| GET | `/notifications/` | List the current user's notifications |
| GET | `/notifications/unread-count` | Read unread count |
| PATCH | `/notifications/{notification_id}/read` | Mark one notification read |
| PATCH | `/notifications/read-all` | Mark notifications read |
| GET | `/audit-logs/` | Filter/list durable audit records; admin only |
| GET | `/audit-logs/{audit_id}` | Read an audit record; admin only |
| GET | `/trash/tasks`, `/trash/lists`, `/trash/teams`, `/trash/comments`, `/trash/attachments` | List trash by resource type |
| POST | `/trash/tasks/{task_id}/restore` | Restore a task/family |
| POST | `/trash/lists/{list_id}/restore` | Restore a deleted list |
| POST | `/trash/teams/{team_id}/restore` | Restore a deleted team |
| POST | `/trash/comments/{comment_id}/restore` | Restore a comment |
| POST | `/trash/attachments/{attachment_id}/restore` | Restore an attachment |

## Errors and concurrent changes

Domain errors generally use a JSON detail string:

```json
{
  "detail": "Task not found"
}
```

Validation failures use FastAPI's structured `detail` array, including the field location and validation message. Clients should check both HTTP status and response body.

| Status | Typical meaning |
| --- | --- |
| `400` | Invalid operation, assignment, mention, hierarchy or bulk selection |
| `401` | Missing, invalid, expired, revoked or outdated access token; invalid login credentials |
| `403` | Insufficient role, unverified email, deactivated login or non-admin audit access |
| `404` | Missing, inaccessible or soft-deleted resource on a normal endpoint |
| `409` | Concurrent change, duplicate data, archived-list mutation, invalid status transition or blocked deletion |
| `410` | Expired invitation or expired trash restoration window |
| `413` | Upload exceeds the size limit |
| `415` | Unsupported attachment type |
| `422` | Request schema or query validation failed |
| `503` | Email or storage operation unavailable |

Successful delete operations can return `204` with no response body. Do not call a JSON decoder unconditionally on those responses. Some mutations use version fields and guarded updates; after a conflict, fetch current state before retrying. Keep version values returned by schemas rather than inventing them on the client.

## Database changes

Run Alembic commands from `code practice`, where [alembic.ini](alembic.ini) and [migrations/](migrations/) live.

```powershell
# Apply all committed migrations
.\.venv\Scripts\python.exe -m alembic upgrade head

# Inspect the current revision and schema differences
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check

# After an intentional model change, generate a migration for review
.\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "describe the schema change"
```

Review generated migrations before applying them, especially SQLite batch-table rebuilds, nullability changes and data backfills. Preserve the existing migration history; do not use `stamp head` to hide a schema mismatch. Stop API/worker writes and take a consistent backup before applying changes to a database with data you need to retain.

## Verification

The implemented workflows have been checked manually through Swagger, including permissions, worker delivery, restoration, purging and CSV/PDF downloads. There is no maintained automated regression suite covering the current feature set; a successful import or migration check is not equivalent to end-to-end coverage.

A legacy notification test module exists at `todo_api/services/notifications/tests/test_task_events.py`. Its fixtures still use the earlier boolean task status, so it needs updating before it can be relied on for the current status model. It is not evidence that the current application passes a regression suite.

Useful import check from `code practice`:

```powershell
.\.venv\Scripts\python.exe -c "import sys; sys.path.insert(0, 'To do list API'); from todo_api.main import tdlapp; print('Application imports passed')"
```

For a new environment or a release check:

1. Apply migrations and run `alembic check`.
2. Register, verify and log in; confirm `/users/me` and logout invalidation.
3. Use separate owner, editor, viewer and unrelated accounts to check list permissions.
4. Create a task family; check transitions, assignment, labels, ordering and bulk rollback.
5. Exercise comments, mention delivery, file upload/download and notification preferences with the worker running.
6. Archive/unarchive a list and check future reminder behaviour.
7. Soft-delete disposable resources, restore them, then test expiry/purge on disposable data. Confirm audit records survive.
8. Download CSV/PDF exports, inspect their contents and verify viewer access and unrelated-user rejection.

Use disposable records for destructive checks. Shortening retention for a test must not make real user data eligible for purge.

## Operations and deployment

`run_api.py` is a development launcher. For a configured deployment, run Uvicorn without reload and supervise both the API and worker. For example, from `code practice`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn todo_api.main:tdlapp --app-dir ".\To do list API" --host 0.0.0.0 --port 8000
```

The API and worker must share the same database, signing key and uploaded-file storage. Keep database and upload directories on persistent storage. SQLite-backed job claims and application mutations use guarded transactions; database locking and throughput still need assessment before scaling the service.

Before exposing the API to the frontend or a public network:

- Set real public URLs and serve HTTPS through the deployment environment.
- Configure explicit frontend CORS origins and any exposed download headers. No CORS middleware is currently installed in `main.py`.
- Keep `.env`, databases, uploads and SMTP credentials out of Git. Commit migrations and PDF font assets.
- Back up the database and file storage consistently. The 30-day trash policy does not replace backups.
- Supervise the worker and inspect its logs for retry failures, cancelled jobs, storage errors and purge failures. Keep API and worker clocks accurate.
- Review abuse controls, request limits, dependency versions and operational monitoring for the intended deployment. Requirements are currently unpinned; this README does not claim a production hardening review or load-test result.

Activity logs describe list/task changes for users who can access the resource. Durable audit logs serve a different purpose: permission changes, ownership transfers and deletions remain recorded after resource removal. Audit retention is separate from the 30-day trash policy; no automatic audit expiry is configured.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `ModuleNotFoundError` or missing imports in VS Code | Select `code practice/.venv/Scripts/python.exe` as the interpreter; install requirements with that same interpreter |
| `No module named todo_api` | Use the launchers, or set Uvicorn's `--app-dir` to `To do list API`; the directory name is not the Python package name |
| Settings validation errors | Check `To do list API/.env`, exact field spelling, required values and unexpected settings |
| Missing tables or Alembic reports differences | Run migrations from the directory containing `alembic.ini`; confirm API, worker and Alembic resolve the same database |
| SMTP disconnect or authentication failure | The sender uses implicit TLS: use port `465` for Gmail, the matching sender address and its generated app password |
| Registration returns an email-delivery error | The account may already have been committed; check the account and use resend-verification rather than repeatedly creating it |
| Login/protected requests fail after password change or reactivation | Obtain a fresh access token; older token versions remain invalid |
| Invitation/reset email link does not open a form | These browser forms are frontend responsibilities; submit the token through the documented API flow |
| No notifications arrive | Start the worker, enable the relevant profile flags, check access/verification/account state, future reminder dates and worker logs |
| PDF export reports a missing font | Confirm `todo_api/assets/fonts/DejaVuSans.ttf` is included in the checkout/deployment |
| A file remains on disk after deletion | Soft-deleted attachments retain files until purge; physical cleanup also requires the worker |
| Expired trash has not disappeared | Check worker logs, migrations and whether child records have later retention deadlines; containers wait for their dependencies |
| Browser requests fail although Swagger works | Check frontend origin, CORS configuration and the Authorization header |

