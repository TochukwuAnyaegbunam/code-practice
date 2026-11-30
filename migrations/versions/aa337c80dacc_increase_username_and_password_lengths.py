from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'aa337c80dacc'
down_revision: Union[str, Sequence[str], None] = '5879f92160c8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
   with op.batch_alter_table("users") as batch_op:
       batch_op.alter_column(
           "username",
           existing_type=sa.String(20),
           type_=sa.String(255),
           existing_nullable=False
       )
       batch_op.alter_column(
           "password",
           existing_type=sa.String(20),
           type_=sa.String(255),
           existing_nullable=False
       )

def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "username",
            existing_type=sa.String(255),
            type_=sa.String(20),
            existing_nullable=False
        )
        batch_op.alter_column(
            "password",
            existing_type=sa.String(255),
            type_=sa.String(20),
            existing_nullable=False
        )  