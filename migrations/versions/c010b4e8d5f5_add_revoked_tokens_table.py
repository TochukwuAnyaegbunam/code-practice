from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'c010b4e8d5f5'
down_revision: Union[str, Sequence[str], None] = '0982ac75a457'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table('revoked_tokens',
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('expires_at', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('token_hash')
    )

def downgrade() -> None:
    op.drop_table('revoked_tokens')