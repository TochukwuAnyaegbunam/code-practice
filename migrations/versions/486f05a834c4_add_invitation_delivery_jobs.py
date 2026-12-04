from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa



revision: str = '486f05a834c4'
down_revision: Union[str, Sequence[str], None] = '60878e73c45f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('invitation_deliveries',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('invitation_id', sa.String(length=32), nullable=False),
    sa.Column('invitation_version', sa.Integer(), nullable=False),
    sa.Column('channel', sa.String(length=10), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='pending', nullable=False),
    sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
    sa.Column('available_at', sa.BigInteger(), nullable=False),
    sa.Column('lock_token', sa.String(length=32), nullable=True),
    sa.Column('locked_until', sa.BigInteger(), nullable=True),
    sa.Column('last_error', sa.Text(), nullable=True),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.Column('completed_at', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("channel IN ('email', 'in_app')", name='ck_invitation_deliveries_channel'),
    sa.CheckConstraint("status IN ('pending', 'processing', 'completed', 'cancelled', 'failed')", name='ck_invitation_deliveries_status'),
    sa.CheckConstraint('attempts >= 0', name='ck_invitation_deliveries_attempts'),
    sa.CheckConstraint('invitation_version >= 0', name='ck_invitation_deliveries_version'),
    sa.ForeignKeyConstraint(['invitation_id'], ['invitations.id'], name='fk_invitation_deliveries_invitation_id_invitations', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('invitation_id', 'invitation_version', 'channel', name='uq_invitation_deliveries_invitation_version_channel')
    )
    with op.batch_alter_table('invitation_deliveries', schema=None) as batch_op:
        batch_op.create_index('ix_invitation_deliveries_leases', ['status', 'locked_until'], unique=False)
        batch_op.create_index('ix_invitation_deliveries_ready', ['status', 'available_at'], unique=False)



def downgrade() -> None:
    with op.batch_alter_table('invitation_deliveries', schema=None) as batch_op:
        batch_op.drop_index('ix_invitation_deliveries_ready')
        batch_op.drop_index('ix_invitation_deliveries_leases')

    op.drop_table('invitation_deliveries')
