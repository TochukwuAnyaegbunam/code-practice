from datetime import datetime, timezone
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Text,
    text,
)
from sqlalchemy.orm import mapped_column

from todo_api.database import Base

class TaskComment(Base):
    __tablename__ = "task_comments"

    __table_args__ = (
        CheckConstraint(
            "length(trim(body)) >= 1 AND length(body) <= 5000",
            name="ck_task_comments_body_length",
        ),
        CheckConstraint(
            "version >= 0",
            name="ck_task_comments_version",
        ),
        Index(
            "ix_task_comments_task_created_id",
            "task_id",
            "created_at",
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
            name="fk_task_comments_task_id_tasks",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    author_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_task_comments_author_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    body = mapped_column(
        Text,
        nullable=False,
    )

    version = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )

    created_at = mapped_column(
        BigInteger,
        default=lambda: int(datetime.now(timezone.utc).timestamp()),
        server_default=text("(CAST(strftime('%s', 'now') AS INTEGER))"),
        nullable=False,
    )

    updated_at = mapped_column(
        BigInteger,
        default=lambda: int(datetime.now(timezone.utc).timestamp()),
        onupdate=lambda: int(datetime.now(timezone.utc).timestamp()),
        server_default=text("(CAST(strftime('%s', 'now') AS INTEGER))"),
        nullable=False,
    )