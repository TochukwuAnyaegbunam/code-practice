from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import mapped_column

from todo_api.database import Base


class InvitationDelivery(Base):
    __tablename__ = "invitation_deliveries"

    __table_args__ = (
        UniqueConstraint(
            "invitation_id",
            "invitation_version",
            "channel",
            name="uq_invitation_deliveries_invitation_version_channel",
        ),
        CheckConstraint(
            "channel IN ('email', 'in_app')",
            name="ck_invitation_deliveries_channel",
        ),
        CheckConstraint(
            "status IN "
            "('pending', 'processing', 'completed', 'cancelled', 'failed')",
            name="ck_invitation_deliveries_status",
        ),
        CheckConstraint(
            "attempts >= 0",
            name="ck_invitation_deliveries_attempts",
        ),
        CheckConstraint(
            "invitation_version >= 0",
            name="ck_invitation_deliveries_version",
        ),
        Index(
            "ix_invitation_deliveries_ready",
            "status",
            "available_at",
        ),
        Index(
            "ix_invitation_deliveries_leases",
            "status",
            "locked_until",
        ),
    )

    id = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: uuid4().hex,
    )

    invitation_id = mapped_column(
        String(32),
        ForeignKey(
            "invitations.id",
            name="fk_invitation_deliveries_invitation_id_invitations",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    invitation_version = mapped_column(
        Integer,
        nullable=False,
    )

    channel = mapped_column(
        String(10),
        nullable=False,
    )

    status = mapped_column(
        String(10),
        default="pending",
        server_default="pending",
        nullable=False,
    )

    attempts = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )

    available_at = mapped_column(
        BigInteger,
        nullable=False,
    )

    lock_token = mapped_column(
        String(32),
        nullable=True,
    )

    locked_until = mapped_column(
        BigInteger,
        nullable=True,
    )

    last_error = mapped_column(
        Text,
        nullable=True,
    )

    created_at = mapped_column(
        BigInteger,
        default=lambda: int(datetime.now(timezone.utc).timestamp()),
        nullable=False,
    )

    completed_at = mapped_column(
        BigInteger,
        nullable=True,
    )