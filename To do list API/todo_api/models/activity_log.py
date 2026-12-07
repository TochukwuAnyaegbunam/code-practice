from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import BigInteger, ForeignKey, Index, JSON, String
from sqlalchemy.orm import mapped_column

from todo_api.database import Base


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    __table_args__ = (
        Index(
            "ix_activity_logs_list_created",
            "list_id",
            "created_at",
            "id",
        ),
        Index(
            "ix_activity_logs_task_created",
            "task_id",
            "created_at",
            "id",
        ),
    )

    id = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: uuid4().hex,
    )

    list_id = mapped_column(
        ForeignKey("task_lists.id", ondelete="CASCADE"),
        nullable=True,
    )

    task_id = mapped_column(
        ForeignKey("tasks.id", ondelete="SET NULL"),
        nullable=True,
    )

    actor_id = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    action = mapped_column(
        String(64),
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