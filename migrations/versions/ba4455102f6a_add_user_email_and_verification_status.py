from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'ba4455102f6a'
down_revision: Union[str, Sequence[str], None] = 'aa337c80dacc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("email", sa.String(254), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "email_verified",
                sa.Boolean(),
                server_default=sa.false(),
                nullable=False,
            )
        )
        batch_op.create_unique_constraint(
            "unique_users_email",
            ["email"],
        )

def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint(
            "unique_users_email",
            type_="unique",
        )
        batch_op.drop_column("email_verified")
        batch_op.drop_column("email")