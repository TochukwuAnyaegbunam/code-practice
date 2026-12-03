from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0e3ba953ef0b'
down_revision: Union[str, Sequence[str], None] = '00ab29086c2a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('task_status_history',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('task_id', sa.Integer(), nullable=False),
    sa.Column('list_id', sa.Integer(), nullable=True),
    sa.Column('changed_by_id', sa.Integer(), nullable=True),
    sa.Column('from_status', sa.String(length=20), nullable=True),
    sa.Column('to_status', sa.String(length=20), nullable=False),
    sa.Column('task_version', sa.Integer(), nullable=False),
    sa.Column('changed_at', sa.BigInteger(), nullable=False),
    sa.CheckConstraint("from_status IS NULL OR from_status IN ('pending', 'in_progress', 'resolved', 'postponed')", name='ck_task_status_history_from_status'),
    sa.CheckConstraint("to_status IN ('pending', 'in_progress', 'resolved', 'postponed')", name='ck_task_status_history_to_status'),
    sa.CheckConstraint('from_status IS NULL OR from_status != to_status', name='ck_task_status_history_actual_change'),
    sa.CheckConstraint('task_version >= 0', name='ck_task_status_history_version'),
    sa.ForeignKeyConstraint(['changed_by_id'], ['users.id'], name='fk_task_status_history_changed_by_id_users', ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['list_id'], ['task_lists.id'], name='fk_task_status_history_list_id_task_lists', ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], name='fk_task_status_history_task_id_tasks', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('task_id', 'task_version', name='uq_task_status_history_task_version'),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('task_status_history', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_task_status_history_changed_by_id'), ['changed_by_id'], unique=False)
        batch_op.create_index('ix_task_status_history_list_status_time', ['list_id', 'to_status', 'changed_at', 'task_id'], unique=False)
        batch_op.create_index('ix_task_status_history_task_time', ['task_id', 'changed_at', 'id'], unique=False)




def downgrade() -> None:
    with op.batch_alter_table('task_status_history', schema=None) as batch_op:
        batch_op.drop_index('ix_task_status_history_task_time')
        batch_op.drop_index('ix_task_status_history_list_status_time')
        batch_op.drop_index(batch_op.f('ix_task_status_history_changed_by_id'))

    op.drop_table('task_status_history')
