from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '45523e76912e'
down_revision: Union[str, Sequence[str], None] = 'a2bdc6cb6489'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('notification_deliveries',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('event_key', sa.String(length=255), nullable=False),
    sa.Column('event_type', sa.String(length=50), nullable=False),
    sa.Column('channel', sa.String(length=10), nullable=False),
    sa.Column('title', sa.String(length=150), nullable=False),
    sa.Column('message', sa.Text(), nullable=False),
    sa.Column('data', sa.JSON(), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='pending', nullable=False),
    sa.Column('scheduled_for', sa.BigInteger(), nullable=False),
    sa.Column('available_at', sa.BigInteger(), nullable=False),
    sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
    sa.Column('lock_token', sa.String(length=32), nullable=True),
    sa.Column('locked_until', sa.BigInteger(), nullable=True),
    sa.Column('last_error', sa.Text(), nullable=True),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.Column('completed_at', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("channel IN ('email', 'in_app')", name='ck_notification_deliveries_channel'),
    sa.CheckConstraint("status IN ('pending', 'processing', 'completed', 'cancelled', 'failed')", name='ck_notification_deliveries_status'),
    sa.CheckConstraint('attempts >= 0', name='ck_notification_deliveries_attempts'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('event_key', 'channel', name='uq_notification_deliveries_event_channel')
    )
    with op.batch_alter_table('notification_deliveries', schema=None) as batch_op:
        batch_op.create_index('ix_notification_deliveries_leases', ['status', 'locked_until'], unique=False)
        batch_op.create_index('ix_notification_deliveries_ready', ['status', 'available_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_notification_deliveries_user_id'), ['user_id'], unique=False)

    with op.batch_alter_table('tasks', schema=None) as batch_op:
        batch_op.add_column(sa.Column('due_at', sa.BigInteger(), nullable=True))
        batch_op.add_column(sa.Column('reminder_at', sa.BigInteger(), nullable=True))
        batch_op.add_column(sa.Column('due_reminder_minutes', sa.Integer(), server_default='30', nullable=False))
        batch_op.add_column(sa.Column('overdue_reminder_minutes', sa.Integer(), server_default='30', nullable=False))
        batch_op.add_column(sa.Column('schedule_version', sa.Integer(), server_default='0', nullable=False))
        batch_op.create_index(batch_op.f('ix_tasks_due_at'), ['due_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_tasks_reminder_at'), ['reminder_at'], unique=False)

def downgrade() -> None:
    with op.batch_alter_table('tasks', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_tasks_reminder_at'))
        batch_op.drop_index(batch_op.f('ix_tasks_due_at'))
        batch_op.drop_column('schedule_version')
        batch_op.drop_column('overdue_reminder_minutes')
        batch_op.drop_column('due_reminder_minutes')
        batch_op.drop_column('reminder_at')
        batch_op.drop_column('due_at')

    with op.batch_alter_table('notification_deliveries', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_notification_deliveries_user_id'))
        batch_op.drop_index('ix_notification_deliveries_ready')
        batch_op.drop_index('ix_notification_deliveries_leases')

    op.drop_table('notification_deliveries')