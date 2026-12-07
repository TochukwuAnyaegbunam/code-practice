from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '7e4b3c681435'
down_revision: Union[str, Sequence[str], None] = '486f05a834c4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('activity_logs',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('list_id', sa.Integer(), nullable=True),
    sa.Column('task_id', sa.Integer(), nullable=True),
    sa.Column('actor_id', sa.Integer(), nullable=True),
    sa.Column('action', sa.String(length=64), nullable=False),
    sa.Column('data', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['actor_id'], ['users.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['list_id'], ['task_lists.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('activity_logs', schema=None) as batch_op:
        batch_op.create_index('ix_activity_logs_list_created', ['list_id', 'created_at', 'id'], unique=False)
        batch_op.create_index('ix_activity_logs_task_created', ['task_id', 'created_at', 'id'], unique=False)

    


def downgrade() -> None:
    with op.batch_alter_table('activity_logs', schema=None) as batch_op:
        batch_op.drop_index('ix_activity_logs_task_created')
        batch_op.drop_index('ix_activity_logs_list_created')

    op.drop_table('activity_logs')
