from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '3ef989dc951a'
down_revision: Union[str, Sequence[str], None] = 'd13335c533ed'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table('avatar_cleanup_jobs',
    sa.Column('avatar_key', sa.String(length=255), nullable=False),
    sa.Column('available_at', sa.BigInteger(), nullable=False),
    sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
    sa.Column('last_error', sa.Text(), nullable=True),
    sa.CheckConstraint('attempts >= 0', name='ck_avatar_cleanup_jobs_attempts'),
    sa.PrimaryKeyConstraint('avatar_key')
    )
    with op.batch_alter_table('avatar_cleanup_jobs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_avatar_cleanup_jobs_available_at'), 
                              ['available_at'], 
                              unique=False)
    with op.batch_alter_table(
        "users",
        recreate="always",
        table_kwargs={"sqlite_autoincrement": True},
    ):
        pass

def downgrade() -> None:
    with op.batch_alter_table('avatar_cleanup_jobs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_avatar_cleanup_jobs_available_at'))

    op.drop_table('avatar_cleanup_jobs')

    with op.batch_alter_table(
        "users",
        recreate="always",
        table_kwargs={"sqlite_autoincrement": False},
    ):
        pass