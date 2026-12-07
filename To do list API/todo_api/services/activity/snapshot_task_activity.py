from todo_api.models.task import Tasks


def snapshot_task_activity(task: Tasks) -> dict[str, object]:
    fields = (
        "Name",
        "Description",
        "Status",
        "priority",
        "user_id",
        "owner_id",
        "team_id",
        "list_id",
        "parent_task_id",
        "position",
        "due_at",
        "reminder_at",
        "due_reminder_minutes",
        "overdue_reminder_minutes",
    )

    return {
        field: getattr(task, field)
        for field in fields
    }