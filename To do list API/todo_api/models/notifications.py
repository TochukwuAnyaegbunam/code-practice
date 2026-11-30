from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import BigInteger, ForeignKey, Index, JSON, String, Text
from sqlalchemy.orm import mapped_column

from todo_api.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    __table_args__ = (
        Index(
            "ix_notifications_user_created",
            "user_id",
            "created_at",
            "id",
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
    )

    event_key = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )

    event_type = mapped_column(
        String(50),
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

    created_at = mapped_column(
        BigInteger,
        default=lambda: int(datetime.now(timezone.utc).timestamp()),
        nullable=False,
    )

    read_at = mapped_column(
        BigInteger,
        nullable=True,
    )