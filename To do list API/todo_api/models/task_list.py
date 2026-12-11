from datetime import datetime, timezone
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import mapped_column

from todo_api.database import Base

class TaskList(Base):
    __tablename__ = "task_lists"

    __table_args__ = (
        CheckConstraint(
            "(deleted_at IS NULL AND purge_after IS NULL AND "
            "deleted_by_id IS NULL AND deletion_batch_id IS NULL) OR "
            "(deleted_at IS NOT NULL AND purge_after IS NOT NULL AND "
            "purge_after > deleted_at AND deletion_batch_id IS NOT NULL)",
            name="ck_task_lists_soft_delete_state",
        ),
        CheckConstraint(
            "version >= 0",
            name="ck_task_lists_version",
        ),
        {"sqlite_autoincrement": True},
    )
   
    id = mapped_column(
        Integer,
        primary_key=True,
    )

    name = mapped_column(
        String(100),
        nullable=False,
    )

    owner_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_task_lists_owner_id_users",
        ),
        nullable=False,
        index=True,
    )

    team_id = mapped_column(
        Integer,
        ForeignKey(
            "teams.id",
            name="fk_task_lists_team_id_teams",
        ),
        nullable=True,
        index=True,
    )

    archived_at = mapped_column(
        BigInteger,
        nullable=True,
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
        nullable=False,
    )

    updated_at = mapped_column(
        BigInteger,
        default=lambda: int(datetime.now(timezone.utc).timestamp()),
        onupdate=lambda: int(datetime.now(timezone.utc).timestamp()),
        nullable=False,
    )

    deleted_at = mapped_column(BigInteger, nullable=True)
    purge_after = mapped_column(BigInteger, nullable=True, index=True)
    deleted_by_id = mapped_column(Integer, nullable=True)
    deletion_batch_id = mapped_column(String(32), nullable=True, index=True)
