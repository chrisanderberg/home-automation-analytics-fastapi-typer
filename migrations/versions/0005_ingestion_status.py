"""Store only the latest ingestion summary per control."""
from alembic import op
import sqlalchemy as sa

revision = '0005'
down_revision = '0004'


def upgrade() -> None:
    op.add_column('controls', sa.Column('latest_new_evidence_at', sa.DateTime(timezone=True)))
    op.add_column('controls', sa.Column('accepted_new_count', sa.BigInteger(), nullable=False, server_default='0'))
    op.add_column('controls', sa.Column('duplicate_count', sa.BigInteger(), nullable=False, server_default='0'))


def downgrade() -> None:
    for name in ('duplicate_count', 'accepted_new_count', 'latest_new_evidence_at'):
        op.drop_column('controls', name)
