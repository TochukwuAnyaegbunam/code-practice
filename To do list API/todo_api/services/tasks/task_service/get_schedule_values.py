from datetime import datetime, timezone

from todo_api.models.task import Tasks
from todo_api.schemas.tasks.task_fields import TaskFields
from todo_api.services.tasks.exceptions import TaskScheduleError


def get_schedule_values(
    task_data: TaskFields,
    task: Tasks | None = None,
) -> dict:
    field_names = {
        "due_at",
        "reminder_at",
        "due_reminder_minutes",
        "overdue_reminder_minutes",
    }

    values = task_data.model_dump(
        include=field_names,
        exclude_unset=task is not None,
    )

    now = int(datetime.now(timezone.utc).timestamp())

    for field in ("due_at", "reminder_at"):
        if field not in values or values[field] is None:
            continue

        timestamp = int(values[field].timestamp())
        previous_value = getattr(task, field) if task is not None else None

        if timestamp != previous_value and timestamp <= now:
            raise TaskScheduleError(f"{field} must be in the future")

        values[field] = timestamp

    due_at = values.get(
        "due_at",
        task.due_at if task is not None else None,
    )
    reminder_at = values.get(
        "reminder_at",
        task.reminder_at if task is not None else None,
    )

    if (
        due_at is not None
        and reminder_at is not None
        and reminder_at > due_at
    ):
        raise TaskScheduleError(
            "The custom reminder must be at or before the deadline"
        )

    return values
