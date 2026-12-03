from datetime import datetime, timezone

from sqlalchemy import BigInteger, ForeignKey, Integer
from sqlalchemy.orm import mapped_column

from todo_api.database import Base

class TaskLabel(Base):
    __tablename__ = "task_labels"

    task_id = mapped_column(
        Integer,
        ForeignKey(
            "tasks.id",
            name="fk_task_labels_task_id_tasks",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )

    label_id = mapped_column(
        Integer,
        ForeignKey(
            "labels.id",
            name="fk_task_labels_label_id_labels",
            ondelete="CASCADE",
        ),
        primary_key=True,
        index=True,
    )

    added_by_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_task_labels_added_by_id_users",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    created_at = mapped_column(
        BigInteger,
        default=lambda: int(datetime.now(timezone.utc).timestamp()),
        nullable=False,
    )