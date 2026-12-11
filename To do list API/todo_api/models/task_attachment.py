from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import mapped_column

from todo_api.constants.attachments import MAX_ATTACHMENT_BYTES
from todo_api.database import Base

class TaskAttachment(Base):
    __tablename__ = "task_attachments"

    __table_args__ = (
        CheckConstraint(
            "(deleted_at IS NULL AND purge_after IS NULL AND "
            "deleted_by_id IS NULL AND deletion_batch_id IS NULL) OR "
            "(deleted_at IS NOT NULL AND purge_after IS NOT NULL AND "
            "purge_after > deleted_at AND deletion_batch_id IS NOT NULL)",
            name="ck_task_attachments_soft_delete_state",
        ),
        CheckConstraint(
            f"size_bytes > 0 AND size_bytes <= {MAX_ATTACHMENT_BYTES}",
            name="ck_task_attachments_size",
        ),
        Index(
            "ix_task_attachments_task_created_id",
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
            name="fk_task_attachments_task_id_tasks",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    uploader_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_task_attachments_uploader_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    storage_key = mapped_column(
        String(32),
        default=lambda: uuid4().hex,
        nullable=False,
        unique=True,
    )

    original_filename = mapped_column(
        String(255),
        nullable=False,
    )

    content_type = mapped_column(
        String(127),
        nullable=False,
    )

    size_bytes = mapped_column(
        BigInteger,
        nullable=False,
    )

    created_at = mapped_column(
        BigInteger,
        default=lambda: int(datetime.now(timezone.utc).timestamp()),
        server_default=text("(CAST(strftime('%s', 'now') AS INTEGER))"),
        nullable=False,
    )

    deleted_at = mapped_column(BigInteger, nullable=True)
    purge_after = mapped_column(BigInteger, nullable=True, index=True)
    deleted_by_id = mapped_column(Integer, nullable=True)
    deletion_batch_id = mapped_column(String(32), nullable=True, index=True)
