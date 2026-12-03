from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import mapped_column

from todo_api.database import Base


class TaskStatusHistory(Base):
    __tablename__ = "task_status_history"

    __table_args__ = (
        CheckConstraint(
            "from_status IS NULL OR "
            "from_status IN "
            "('pending', 'in_progress', 'resolved', 'postponed')",
            name="ck_task_status_history_from_status",
        ),
        CheckConstraint(
            "to_status IN "
            "('pending', 'in_progress', 'resolved', 'postponed')",
            name="ck_task_status_history_to_status",
        ),
        CheckConstraint(
            "from_status IS NULL OR from_status != to_status",
            name="ck_task_status_history_actual_change",
        ),
        CheckConstraint(
            "task_version >= 0",
            name="ck_task_status_history_version",
        ),
        UniqueConstraint(
            "task_id",
            "task_version",
            name="uq_task_status_history_task_version",
        ),
        Index(
            "ix_task_status_history_list_status_time",
            "list_id",
            "to_status",
            "changed_at",
            "task_id",
        ),
        Index(
            "ix_task_status_history_task_time",
            "task_id",
            "changed_at",
            "id",
        ),
        {"sqlite_autoincrement": True},
    )

    id = mapped_column(
        Integer,
        primary_key=True,
    )

    task_id = mapped_column(
        Integer,
        ForeignKey(
            "tasks.id",
            name="fk_task_status_history_task_id_tasks",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    list_id = mapped_column(
        Integer,
        ForeignKey(
            "task_lists.id",
            name="fk_task_status_history_list_id_task_lists",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    changed_by_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_task_status_history_changed_by_id_users",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    from_status = mapped_column(
        String(20),
        nullable=True,
    )

    to_status = mapped_column(
        String(20),
        nullable=False,
    )

    task_version = mapped_column(
        Integer,
        nullable=False,
    )

    changed_at = mapped_column(
        BigInteger,
        default=lambda: int(datetime.now(timezone.utc).timestamp()),
        nullable=False,
    )