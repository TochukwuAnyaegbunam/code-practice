from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.notifications import Notification
from todo_api.schemas.notifications import (
    MarkAllReadResponse,
    NotificationListResponse,
    NotificationResponse,
    UnreadCountResponse,
)
from todo_api.services.notifications.exceptions import NotificationNotFoundError
from todo_api.services.transactions import commit_changes


async def list_notifications(
    database: AsyncSession,
    user_id: int,
    unread_only: bool,
    limit: int,
    offset: int,
) -> NotificationListResponse:
    conditions = [Notification.user_id == user_id]

    if unread_only:
        conditions.append(Notification.read_at.is_(None))

    total = await database.scalar(
        select(func.count()).select_from(Notification).where(*conditions)
    )

    notifications = await database.scalars(
        select(Notification)
        .where(*conditions)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
        .offset(offset)
    )

    return NotificationListResponse(
        items=[
            NotificationResponse.model_validate(notification)
            for notification in notifications.all()
        ],
        total=total or 0,
        limit=limit,
        offset=offset,
    )


async def count_unread(
    database: AsyncSession,
    user_id: int,
) -> UnreadCountResponse:
    count = await database.scalar(
        select(func.count())
        .select_from(Notification)
        .where(
            Notification.user_id == user_id,
            Notification.read_at.is_(None),
        )
    )

    return UnreadCountResponse(count=count or 0)


async def mark_as_read(
    database: AsyncSession,
    user_id: int,
    notification_id: str,
) -> Notification:
    now = int(datetime.now(timezone.utc).timestamp())

    statement = (
        update(Notification)
        .where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
        .values(read_at=func.coalesce(Notification.read_at, now))
        .returning(Notification)
    )

    try:
        notification = await database.scalar(
            statement,
            execution_options={"synchronize_session": False},
        )

        if notification is None:
            raise NotificationNotFoundError()

        await commit_changes(database)
    except (SQLAlchemyError, NotificationNotFoundError):
        await database.rollback()
        raise

    return notification


async def mark_all_as_read(
    database: AsyncSession,
    user_id: int,
) -> MarkAllReadResponse:
    now = int(datetime.now(timezone.utc).timestamp())

    statement = (
        update(Notification)
        .where(
            Notification.user_id == user_id,
            Notification.read_at.is_(None),
        )
        .values(read_at=now)
    )

    try:
        result = await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )
        updated_count = result.rowcount
        await commit_changes(database)
    except SQLAlchemyError:
        await database.rollback()
        raise

    return MarkAllReadResponse(updated_count=updated_count)
