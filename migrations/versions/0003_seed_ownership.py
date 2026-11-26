"""Persist seed manifests and exclusive control ownership."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '0003'
down_revision = '0002'


def upgrade() -> None:
    op.create_table('seeds',
        sa.Column('scenario', sa.Text(), primary_key=True),
        sa.Column('version', sa.Integer(), primary_key=True),
        sa.Column('fingerprint', sa.Text(), nullable=False),
        sa.Column('manifest', JSONB(), nullable=False),
        sa.CheckConstraint('version > 0', name='seed_positive_version'))
    op.create_table('seed_controls',
        sa.Column('control_id', sa.Text(), sa.ForeignKey('controls.id'), primary_key=True),
        sa.Column('scenario', sa.Text(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['scenario', 'version'], ['seeds.scenario', 'seeds.version']))


def downgrade() -> None:
    op.drop_table('seed_controls')
    op.drop_table('seeds')
