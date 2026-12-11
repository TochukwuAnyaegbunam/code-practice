import logging
from uuid import uuid4
from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.database import async_session_factory
from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.notifications import Notification
from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.team_members import TeamMembers
from todo_api.models.user import User
from todo_api.enums.task_status import TaskStatus
from todo_api.services.notifications.job_service import (
    LEASE_SECONDS,
    complete_delivery,
    current_timestamp,
    owned_job_filter,
)
from todo_api.services.notifications.reminder_service import REMINDER_EVENTS
from todo_api.services.notifications.task_event_service import TASK_EVENTS
from todo_api.services.tasks.permissions import task_visibility_filter
from todo_api.services.soft_delete.list_is_live import list_is_live
from todo_api.services.users.email_service import send_notification_email
from todo_api.services.notifications.mention_events import COMMENT_MENTION_EVENT
from todo_api.services.notifications.mention_skip_reason import mention_skip_reason

logger = logging.getLogger(__name__)

async def _reminder_skip_reason(
    database: AsyncSession,
    job: NotificationDelivery,
    recipient: User,
    task: Tasks,
) -> str | None:
    if not recipient.task_reminders:
        return "Task reminders are disabled"

    schedule_version = job.data.get("schedule_version")

    if type(schedule_version) is not int:
        return "Invalid schedule version"

    if task.schedule_version != schedule_version:
        return "Reminder belongs to an old schedule"

    if task.user_id != recipient.id:
        return "Task has a different assignee"

    if task.Status==TaskStatus.RESOLVED.value:
        return "Task is complete"

    if task.list_id is not None:
        task_list = await database.scalar(
            select(TaskList)
            .where(TaskList.id == task.list_id, list_is_live())
            .execution_options(populate_existing=True)
        )

        if task_list is None:
            return "Task list no longer exists"

        if task_list.archived_at is not None:
            return "Task list is archived"

    if task.team_id is not None:
        membership = await database.get(
            TeamMembers,
            (task.team_id, recipient.id),
        )

        if membership is None:
            return "Recipient no longer belongs to the team"

    now = current_timestamp()

    if job.event_type == "task_due":
        if task.due_at is None:
            return "Task no longer has a deadline"

        expected_time = task.due_at - task.due_reminder_minutes * 60

        if now >= task.due_at:
            return "Advance reminder is no longer relevant"

    elif job.event_type == "task_overdue":
        if task.due_at is None:
            return "Task no longer has a deadline"

        expected_time = task.due_at + task.overdue_reminder_minutes * 60

    else:
        if task.reminder_at is None:
            return "Custom reminder was removed"

        expected_time = task.reminder_at

    if job.scheduled_for != expected_time:
        return "Reminder time no longer matches the task"

    return None


async def _skip_reason(
    database: AsyncSession,
    job: NotificationDelivery,
    recipient: User | None,
) -> str | None:
    if recipient is None :
        return "Recipient no longer exists"

    if not recipient.is_active:
        return "Recipient account is deactivated"

    if not recipient.email_verified:
        return "Recipient email is uncerified"
    
    if job.channel == "email" and not recipient.email_notifications:
        return "Email notifications are disabled"

    if job.channel == "in_app" and not recipient.in_app_notifications:
        return "In-app notifications are disabled"

    if job.event_type not in (*REMINDER_EVENTS, *TASK_EVENTS, COMMENT_MENTION_EVENT):
        return "Unsupported notification event"

    if not isinstance(job.data, dict):
        return "Invalid notification data"

    task_id = job.data.get("task_id")

    if type(task_id) is not int:
        return "Invalid task ID"

    task = await database.scalar(
        select(Tasks).where(
            Tasks.id == task_id,
            task_visibility_filter(recipient),
        ).execution_options(populate_existing=True)
    )

    if task is None:
        return "Task was deleted or recipient no longer has access"

    if job.event_type == COMMENT_MENTION_EVENT:
        return await mention_skip_reason(
            database,
            job,
            recipient,
            task,
        )

    if job.event_type in REMINDER_EVENTS:
        return await _reminder_skip_reason(database, job, recipient, task)

    if job.event_type == "task_assigned":
        if (
            task.user_id != recipient.id
            or job.data.get("assignee_id") != recipient.id
            or job.data.get("team_id") != task.team_id
        ):
            return "Task assignment is no longer current"

    return None

async def _prepare_delivery(
    job_id: str,
    lock_token: str,
) -> tuple[str, str, str] | None:
    async with async_session_factory() as database:
        statement = (
            update(NotificationDelivery).where(owned_job_filter(job_id, lock_token))
            .values(
                locked_until=current_timestamp() + LEASE_SECONDS,
            ).returning(NotificationDelivery.id)
        )

        owned_id = await database.scalar(
            statement,
            execution_options={"synchronize_session": False},
        )

        if owned_id is None:
            await database.rollback()
            return None

        job = await database.get(NotificationDelivery, job_id)
        recipient = await database.get(User, job.user_id)

        reason = await _skip_reason(database, job, recipient)

        if reason is not None:
            await database.execute(
                update(NotificationDelivery).where(owned_job_filter(job_id, lock_token))
                .values(
                    status="cancelled",
                    lock_token=None,
                    locked_until=None,
                    last_error=reason,
                ),
                execution_options={"synchronize_session": False},
            )

            await database.commit()
            return None

        if job.channel == "in_app":
            await database.execute(
                insert(Notification).values(
                    id=uuid4().hex,
                    user_id=job.user_id,
                    event_key=job.event_key,
                    event_type=job.event_type,
                    title=job.title,
                    message=job.message,
                    data=job.data,
                    created_at=current_timestamp(),
                ).on_conflict_do_nothing(
                    index_elements=["event_key"],
                )
            )

            await database.execute(
                update(NotificationDelivery).where(owned_job_filter(job_id, lock_token))
                .values(
                    status="completed",
                    completed_at=current_timestamp(),
                    lock_token=None,
                    locked_until=None,
                    last_error=None,
                ),
                execution_options={"synchronize_session": False},
            )

            await database.commit()
            return None

        email_details = (
            recipient.email,
            job.title,
            job.message,
        )

        await database.commit()
        return email_details


async def deliver_notification(
    job_id: str,
    lock_token: str,
) -> None:
    email_details = await _prepare_delivery(job_id, lock_token)

    if email_details is None:
        return

    email, title, body = email_details

    await send_notification_email(
        email=email,
        title=title,
        body=body,
    )

    completed = await complete_delivery(job_id, lock_token)

    if not completed:
        logger.warning(
            "Email was sent but delivery %s no longer has its original lease",
            job_id,
        )
