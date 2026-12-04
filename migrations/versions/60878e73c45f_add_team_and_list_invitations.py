from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '60878e73c45f'
down_revision: Union[str, Sequence[str], None] = '0e3ba953ef0b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('invitations',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('recipient_email', sa.String(length=254), nullable=False),
    sa.Column('recipient_id', sa.Integer(), nullable=True),
    sa.Column('invited_by_id', sa.Integer(), nullable=True),
    sa.Column('team_id', sa.Integer(), nullable=True),
    sa.Column('list_id', sa.Integer(), nullable=True),
    sa.Column('list_role', sa.String(length=10), nullable=True),
    sa.Column('status', sa.String(length=10), server_default='pending', nullable=False),
    sa.Column('version', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.Column('expires_at', sa.BigInteger(), nullable=False),
    sa.Column('closed_at', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("(status = 'pending' AND closed_at IS NULL) OR (status != 'pending' AND closed_at IS NOT NULL)", name='ck_invitations_closed_at'),
    sa.CheckConstraint("(team_id IS NOT NULL AND list_id IS NULL AND list_role IS NULL) OR (team_id IS NULL AND list_id IS NOT NULL AND list_role IS NOT NULL AND list_role IN ('editor', 'viewer'))", name='ck_invitations_scope_and_role'),
    sa.CheckConstraint("status IN ('pending', 'accepted', 'declined', 'revoked', 'expired')", name='ck_invitations_status'),
    sa.CheckConstraint('expires_at > created_at', name='ck_invitations_expiry'),
    sa.CheckConstraint('version >= 0', name='ck_invitations_version'),
    sa.ForeignKeyConstraint(['invited_by_id'], ['users.id'], name='fk_invitations_invited_by_id_users', ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['list_id'], ['task_lists.id'], name='fk_invitations_list_id_task_lists', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['recipient_id'], ['users.id'], name='fk_invitations_recipient_id_users', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['team_id'], ['teams.id'], name='fk_invitations_team_id_teams', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('invitations', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_invitations_invited_by_id'), ['invited_by_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_invitations_list_id'), ['list_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_invitations_recipient_email'), ['recipient_email'], unique=False)
        batch_op.create_index(batch_op.f('ix_invitations_recipient_id'), ['recipient_id'], unique=False)
        batch_op.create_index('ix_invitations_status_expiry', ['status', 'expires_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_invitations_team_id'), ['team_id'], unique=False)
        batch_op.create_index('uq_invitations_pending_list_email', ['list_id', 'recipient_email'], unique=True, sqlite_where=sa.text("status = 'pending' AND list_id IS NOT NULL"))
        batch_op.create_index('uq_invitations_pending_team_email', ['team_id', 'recipient_email'], unique=True, sqlite_where=sa.text("status = 'pending' AND team_id IS NOT NULL"))



def downgrade() -> None:
    with op.batch_alter_table('invitations', schema=None) as batch_op:
        batch_op.drop_index('uq_invitations_pending_team_email', sqlite_where=sa.text("status = 'pending' AND team_id IS NOT NULL"))
        batch_op.drop_index('uq_invitations_pending_list_email', sqlite_where=sa.text("status = 'pending' AND list_id IS NOT NULL"))
        batch_op.drop_index(batch_op.f('ix_invitations_team_id'))
        batch_op.drop_index('ix_invitations_status_expiry')
        batch_op.drop_index(batch_op.f('ix_invitations_recipient_id'))
        batch_op.drop_index(batch_op.f('ix_invitations_recipient_email'))
        batch_op.drop_index(batch_op.f('ix_invitations_list_id'))
        batch_op.drop_index(batch_op.f('ix_invitations_invited_by_id'))

    op.drop_table('invitations')
