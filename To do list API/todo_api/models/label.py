from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import mapped_column

from todo_api.database import Base

class Label(Base):
    __tablename__ = "labels"

    __table_args__ = (
        CheckConstraint(
            "(owner_id IS NOT NULL AND team_id IS NULL) OR "
            "(owner_id IS NULL AND team_id IS NOT NULL)",
            name="ck_labels_single_scope",
        ),
        CheckConstraint(
            "version >= 0",
            name="ck_labels_version",
        ),
        UniqueConstraint(
            "owner_id",
            "name_key",
            name="uq_labels_owner_name_key",
        ),
        UniqueConstraint(
            "team_id",
            "name_key",
            name="uq_labels_team_name_key",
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

    name_key = mapped_column(
        String(300),
        nullable=False,
    )

    color = mapped_column(
        String(7),
        default="#64748B",
        server_default="#64748B",
        nullable=False,
    )

    owner_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_labels_owner_id_users",
            ondelete="CASCADE",
        ),
        nullable=True,
        index=True,
    )

    team_id = mapped_column(
        Integer,
        ForeignKey(
            "teams.id",
            name="fk_labels_team_id_teams",
            ondelete="CASCADE",
        ),
        nullable=True,
        index=True,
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