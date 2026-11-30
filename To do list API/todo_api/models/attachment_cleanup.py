from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import mapped_column

from todo_api.database import Base

class AttachmentCleanup(Base):
    __tablename__ = "attachment_cleanup_jobs"

    __table_args__ = (
        CheckConstraint(
            "attempts >= 0",
            name="ck_attachment_cleanup_jobs_attempts",
        ),
    )

    storage_key = mapped_column(
        String(32),
        primary_key=True,
    )

    available_at = mapped_column(
        BigInteger,
        nullable=False,
        index=True,
    )

    attempts = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )

    last_error = mapped_column(
        Text,
        nullable=True,
    )