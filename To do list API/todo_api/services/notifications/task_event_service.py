from datetime import datetime, timezone
from sqlalchemy import select

from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.task import Tasks
from todo_api.models.teams import Team
from todo_api.services.soft_delete.task_is_live import task_is_live
from todo_api.services.notifications.event_keys import build_event_key
from todo_api.enums.task_status import TaskStatus


TASK_EVENTS = ("task_assigned", "task_updated", "task_completed")

TRACKED_FIELDS = (
    "Name",
    "Description",
    "priority",
    "Status",
    "owner_id",
    "list_id",
    "due_at",
    "reminder_at",
    "due_reminder_minutes",
    "overdue_reminder_minutes",
)


def snapshot_task(task: Tasks) -> dict[str, object]:
    return {field: getattr(task, field) for field in TRACKED_FIELDS}


async def _queue_event(
    database: AsyncSession,
    task: Tasks,
    actor_id: int,
    recipient_ids: set[int],
    event_type: str,
    title: str,
    message: str,
    changed_fields: list[str],
) -> None:
    live_id = await database.scalar(
        select(Tasks.id).where(Tasks.id == task.id, task_is_live())
    )

    if live_id is None:
        return

    now = int(datetime.now(timezone.utc).timestamp())

    for recipient_id in sorted(recipient_ids - {actor_id}):
        event_key = build_event_key(
            task_id=task.id,
            event_type=event_type,
            event_id=f"change-{task.schedule_version}",
            recipient_id=recipient_id,
        )

        for channel in ("email", "in_app"):
            database.add(
                NotificationDelivery(
                    user_id=recipient_id,
                    event_key=event_key,
                    event_type=event_type,
                    channel=channel,
                    title=title,
                    message=message,
                    data={
                        "task_id": task.id,
                        "list_id": task.list_id,
                        "team_id": task.team_id,
                        "actor_id": actor_id,
                        "assignee_id": task.user_id,
                        "creator_id": task.creator_id,
                        "owner_id": task.owner_id,
                        "schedule_version": task.schedule_version,
                        "status": task.Status,
                        "priority": task.priority,
                        "changed_fields": changed_fields,
                    },
                    scheduled_for=now,
                    available_at=now,
                )
            )


async def queue_assignment_notification(
    database: AsyncSession,
    task: Tasks,
    actor_id: int,
    changed_fields: list[str],
) -> None:
    await _queue_event(
        database=database,
        task=task,
        actor_id=actor_id,
        recipient_ids={task.user_id},
        event_type="task_assigned",
        title="Task assigned",
        message=f'You were assigned the task "{task.Name}".',
        changed_fields=changed_fields,
    )


async def queue_task_change_notifications(
    database: AsyncSession,
    task: Tasks,
    actor_id: int,
    before: dict[str, object],
) -> None:
    changed_fields = [
        field for field in TRACKED_FIELDS
        if before[field] != getattr(task, field)
    ]

    if not changed_fields:
        return

    recipient_ids = {task.owner_id, task.user_id}
    previous_owner_id = before.get("owner_id")

    if "owner_id" in changed_fields and isinstance(previous_owner_id, int):
        recipient_ids.add(previous_owner_id)

    if task.team_id is not None:
        team = await database.get(Team, task.team_id)

        if team is not None:
            recipient_ids.add(team.creator_id)

    completed = (
            before["Status"] != TaskStatus.RESOLVED.value
            and task.Status == TaskStatus.RESOLVED.value
    )
    
    await _queue_event(
        database=database,
        task=task,
        actor_id=actor_id,
        recipient_ids=recipient_ids,
        event_type="task_completed" if completed else "task_updated",
        title="Task completed" if completed else "Task updated",
        message=(
            f'The task "{task.Name}" was completed.'
            if completed
            else f'The task "{task.Name}" was updated.'
        ),
        changed_fields=changed_fields,
    )
