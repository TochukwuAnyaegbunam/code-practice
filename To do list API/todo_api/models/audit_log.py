from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import BigInteger, Index, Integer, JSON, String
from sqlalchemy.orm import mapped_column

from todo_api.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    __table_args__ = (
        Index(
            "ix_audit_logs_target_created",
            "target_type",
            "target_id",
            "created_at",
            "id",
        ),
        Index(
            "ix_audit_logs_actor_created",
            "actor_id",
            "created_at",
            "id",
        ),
        Index(
            "ix_audit_logs_list_created",
            "list_id",
            "created_at",
            "id",
        ),
        Index(
            "ix_audit_logs_team_created",
            "team_id",
            "created_at",
            "id",
        ),
    )

    id = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: uuid4().hex,
    )

    actor_id = mapped_column(
        Integer,
        nullable=True,
    )

    action = mapped_column(
        String(64),
        nullable=False,
    )

    target_type = mapped_column(
        String(40),
        nullable=False,
    )

    target_id = mapped_column(
        String(64),
        nullable=False,
    )

    list_id = mapped_column(
        Integer,
        nullable=True,
    )

    team_id = mapped_column(
        Integer,
        nullable=True,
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