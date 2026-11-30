from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import mapped_column

from todo_api.database import Base


class NotificationDelivery(Base):
    __tablename__ = "notification_deliveries"

    __table_args__ = (
        UniqueConstraint(
            "event_key",
            "channel",
            name="uq_notification_deliveries_event_channel",
        ),
        CheckConstraint(
            "channel IN ('email', 'in_app')",
            name="ck_notification_deliveries_channel",
        ),
        CheckConstraint(
            "status IN "
            "('pending', 'processing', 'completed', 'cancelled', 'failed')",
            name="ck_notification_deliveries_status",
        ),
        CheckConstraint(
            "attempts >= 0",
            name="ck_notification_deliveries_attempts",
        ),
        Index(
            "ix_notification_deliveries_ready",
            "status",
            "available_at",
        ),
        Index(
            "ix_notification_deliveries_leases",
            "status",
            "locked_until",
        ),
    )

    id = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: uuid4().hex,
    )

    user_id = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    event_key = mapped_column(
        String(255),
        nullable=False,
    )

    event_type = mapped_column(
        String(50),
        nullable=False,
    )

    channel = mapped_column(
        String(10),
        nullable=False,
    )

    title = mapped_column(
        String(150),
        nullable=False,
    )

    message = mapped_column(
        Text,
        nullable=False,
    )

    data = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )

    status = mapped_column(
        String(10),
        default="pending",
        server_default="pending",
        nullable=False,
    )

    scheduled_for = mapped_column(
        BigInteger,
        nullable=False,
    )

    available_at = mapped_column(
        BigInteger,
        nullable=False,
    )

    attempts = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )

    lock_token = mapped_column(
        String(32),
        nullable=True,
    )

    locked_until = mapped_column(
        BigInteger,
        nullable=True,
    )

    last_error = mapped_column(
        Text,
        nullable=True,
    )

    created_at = mapped_column(
        BigInteger,
        default=lambda: int(datetime.now(timezone.utc).timestamp()),
        nullable=False,
    )

    completed_at = mapped_column(
        BigInteger,
        nullable=True,
    )