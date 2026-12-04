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

from todo_api.database import Base
from todo_api.enums.invitation_status import InvitationStatus


class Invitation(Base):
    __tablename__ = "invitations"

    __table_args__ = (
        CheckConstraint(
            "(team_id IS NOT NULL AND list_id IS NULL "
            "AND list_role IS NULL) OR "
            "(team_id IS NULL AND list_id IS NOT NULL "
            "AND list_role IS NOT NULL "
            "AND list_role IN ('editor', 'viewer'))",
            name="ck_invitations_scope_and_role",
        ),
        CheckConstraint(
            "status IN "
            "('pending', 'accepted', 'declined', 'revoked', 'expired')",
            name="ck_invitations_status",
        ),
        CheckConstraint(
            "version >= 0",
            name="ck_invitations_version",
        ),
        CheckConstraint(
            "expires_at > created_at",
            name="ck_invitations_expiry",
        ),
        CheckConstraint(
            "(status = 'pending' AND closed_at IS NULL) OR "
            "(status != 'pending' AND closed_at IS NOT NULL)",
            name="ck_invitations_closed_at",
        ),
        Index(
            "uq_invitations_pending_team_email",
            "team_id",
            "recipient_email",
            unique=True,
            sqlite_where=text(
                "status = 'pending' AND team_id IS NOT NULL"
            ),
        ),
        Index(
            "uq_invitations_pending_list_email",
            "list_id",
            "recipient_email",
            unique=True,
            sqlite_where=text(
                "status = 'pending' AND list_id IS NOT NULL"
            ),
        ),
        Index(
            "ix_invitations_status_expiry",
            "status",
            "expires_at",
        ),
    )

    id = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: uuid4().hex,
    )

    recipient_email = mapped_column(
        String(254),
        nullable=False,
        index=True,
    )

    recipient_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_invitations_recipient_id_users",
            ondelete="CASCADE",
        ),
        nullable=True,
        index=True,
    )

    invited_by_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_invitations_invited_by_id_users",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    team_id = mapped_column(
        Integer,
        ForeignKey(
            "teams.id",
            name="fk_invitations_team_id_teams",
            ondelete="CASCADE",
        ),
        nullable=True,
        index=True,
    )

    list_id = mapped_column(
        Integer,
        ForeignKey(
            "task_lists.id",
            name="fk_invitations_list_id_task_lists",
            ondelete="CASCADE",
        ),
        nullable=True,
        index=True,
    )

    list_role = mapped_column(
        String(10),
        nullable=True,
    )

    status = mapped_column(
        String(10),
        default=InvitationStatus.PENDING.value,
        server_default=InvitationStatus.PENDING.value,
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
        nullable=False,
    )

    expires_at = mapped_column(
        BigInteger,
        nullable=False,
    )

    closed_at = mapped_column(
        BigInteger,
        nullable=True,
    )