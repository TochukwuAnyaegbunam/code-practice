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
from todo_api.enums.list_role import ListRole

class TaskListMember(Base):
    __tablename__ = "task_list_members"
    __table_args__ = (
        CheckConstraint(
            "role IN ('editor', 'viewer')",
            name="ck_task_list_members_role",
        ),
    )
    list_id = mapped_column(
        Integer,
        ForeignKey(
            "task_lists.id",
            name="fk_task_list_members_list_id_task_lists",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )

    user_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_task_list_members_user_id_users",
            ondelete="CASCADE",
        ),
        primary_key=True,
        index=True,
    )

    role = mapped_column(
        String(10),
        default=ListRole.VIEWER.value,
        server_default=ListRole.VIEWER.value,
        nullable=False,
    )

    created_at = mapped_column(
        BigInteger,
        default=lambda: int(datetime.now(timezone.utc).timestamp()),
        nullable=False,
    )