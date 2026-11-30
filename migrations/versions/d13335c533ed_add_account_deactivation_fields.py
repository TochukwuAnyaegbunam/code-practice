from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'd13335c533ed'
down_revision: Union[str, Sequence[str], None] = '45523e76912e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "is_active",
                sa.Boolean(),
                server_default=sa.text("1"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "deactivated_at",
                sa.BigInteger(),
                nullable=True,
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("deactivated_at")
        batch_op.drop_column("is_active")