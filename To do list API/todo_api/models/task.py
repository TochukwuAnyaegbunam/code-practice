from datetime import datetime, timezone

from sqlalchemy import text
from todo_api.enums.task_priority import TaskPriority

from sqlalchemy import ForeignKey, Integer, String, Text,BigInteger,CheckConstraint,Index
from sqlalchemy.orm import mapped_column

from todo_api.database import Base
from todo_api.enums.task_status import TaskStatus

class Tasks(Base):
    __tablename__="tasks"
    id=mapped_column(Integer,primary_key=True)
    Name=mapped_column(String(20),nullable=False)
    Description=mapped_column(Text,nullable=True)
    Status = mapped_column(
    String(20),
    default=TaskStatus.PENDING.value,
    server_default=TaskStatus.PENDING.value,
    nullable=False,
)

    priority = mapped_column(
        String(10),
        default=TaskPriority.MEDIUM.value,
        server_default=TaskPriority.MEDIUM.value,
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

    __table_args__ = (

        CheckConstraint(
            "(deleted_at IS NULL AND purge_after IS NULL AND "
            "deleted_by_id IS NULL AND deletion_batch_id IS NULL) OR "
            "(deleted_at IS NOT NULL AND purge_after IS NOT NULL AND "
            "purge_after > deleted_at AND deletion_batch_id IS NOT NULL)",
            name="ck_tasks_soft_delete_state",
        ),

        CheckConstraint(
            "parent_task_id IS NULL OR parent_task_id != id",
            name="ck_tasks_parent_not_self",
        ),

        CheckConstraint(
            "priority IN ('low', 'medium', 'high', 'urgent')",
            name="ck_tasks_priority",
        ),
        CheckConstraint(
            "due_reminder_minutes >= 0",
            name="ck_tasks_due_reminder_minutes",
        ),
        CheckConstraint(
            "overdue_reminder_minutes >= 0",
            name="ck_tasks_overdue_reminder_minutes",
        ),
        CheckConstraint(
            "schedule_version >= 0",
            name="ck_tasks_schedule_version",
        ),
        CheckConstraint(
            "Status IN('pending','in_progress','resolved','postponed')",
            name="ck_tasks_status",
        ),
        Index(
            "ix_tasks_list_parent_position",
            "list_id",
            "parent_task_id",
            "position",
            "id",
),
        {"sqlite_autoincrement": True},
    )

    user_id=mapped_column(
        ForeignKey("users.id"),nullable=False,index=True
    )

    owner_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_tasks_owner_id_users",
        ),
        nullable=False,
        index=True,
    )

    creator_id = mapped_column(
    Integer,
    ForeignKey(
        "users.id",
        name="fk_tasks_creator_id_users",
        ondelete="SET NULL",
    ),
    nullable=True,
    index=True,
    )

    team_id = mapped_column(
    Integer,
    ForeignKey(
        "teams.id",
        name="fk_tasks_team_id_teams",
    ),
    nullable=True,
    index=True,
    )

    due_at = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
    )

    reminder_at = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
    )

    due_reminder_minutes = mapped_column(
        Integer,
        default=30,
        server_default="30",
        nullable=False,
    )

    overdue_reminder_minutes = mapped_column(
        Integer,
        default=30,
        server_default="30",
        nullable=False,
    )

    schedule_version = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )

    list_id = mapped_column(
        Integer,
        ForeignKey(
            "task_lists.id",
            name="fk_tasks_list_id_task_lists",
            ondelete="CASCADE",
        ),
        nullable=True,
        index=True,
    )

    parent_task_id = mapped_column(
        Integer,
        ForeignKey(
            "tasks.id",
            name="fk_tasks_parent_task_id_tasks",
            ondelete="CASCADE",
        ),
        nullable=True,
        index=True,
     )

    position = mapped_column(
    Integer,
    default=0,
    server_default="0",
    nullable=False,
)

    deleted_at = mapped_column(BigInteger, nullable=True)
    purge_after = mapped_column(BigInteger, nullable=True, index=True)
    deleted_by_id = mapped_column(Integer, nullable=True)
    deletion_batch_id = mapped_column(String(32), nullable=True, index=True)
