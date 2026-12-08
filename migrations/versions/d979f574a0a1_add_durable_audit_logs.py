from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd979f574a0a1'
down_revision: Union[str, Sequence[str], None] = '7e4b3c681435'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('audit_logs',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('actor_id', sa.Integer(), nullable=True),
    sa.Column('action', sa.String(length=64), nullable=False),
    sa.Column('target_type', sa.String(length=40), nullable=False),
    sa.Column('target_id', sa.String(length=64), nullable=False),
    sa.Column('list_id', sa.Integer(), nullable=True),
    sa.Column('team_id', sa.Integer(), nullable=True),
    sa.Column('data', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('audit_logs', schema=None) as batch_op:
        batch_op.create_index('ix_audit_logs_actor_created', ['actor_id', 'created_at', 'id'], unique=False)
        batch_op.create_index('ix_audit_logs_list_created', ['list_id', 'created_at', 'id'], unique=False)
        batch_op.create_index('ix_audit_logs_target_created', ['target_type', 'target_id', 'created_at', 'id'], unique=False)
        batch_op.create_index('ix_audit_logs_team_created', ['team_id', 'created_at', 'id'], unique=False)




def downgrade() -> None:
    with op.batch_alter_table('audit_logs', schema=None) as batch_op:
        batch_op.drop_index('ix_audit_logs_team_created')
        batch_op.drop_index('ix_audit_logs_target_created')
        batch_op.drop_index('ix_audit_logs_list_created')
        batch_op.drop_index('ix_audit_logs_actor_created')

    op.drop_table('audit_logs')
