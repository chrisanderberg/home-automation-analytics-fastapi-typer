"""Persist cumulative evidence and successful submission keys.

This is the fresh schema for the unused prototype. The approved real-data
readiness spec explicitly rejects migration/backfill of the earlier development
payload-retaining schema. Discard those development databases rather than
upgrading them; future real-data revisions must use forward migrations.
"""
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'


def upgrade() -> None:
    op.create_table('evidence',
        sa.Column('control_id', sa.Text(), primary_key=True),
        sa.Column('model', sa.Text(), primary_key=True),
        sa.Column('condition', sa.Text(), primary_key=True),
        sa.Column('variant', sa.Text(), primary_key=True),
        *[sa.Column(field, sa.BigInteger(), nullable=False) for field in (
            'acceptable_holding_ms', 'unacceptable_holding_ms',
            'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions')],
        *[sa.CheckConstraint(f'{field} >= 0', name=f'evidence_{field}_nonnegative') for field in (
            'acceptable_holding_ms', 'unacceptable_holding_ms',
            'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions')],
        *[sa.ForeignKeyConstraint(['control_id', field], [f'{table}.control_id', f'{table}.id'])
          for field, table in (('model', 'models'), ('condition', 'conditions'), ('variant', 'variants'))])
    op.create_table('submissions',
        sa.Column('control_id', sa.Text(), sa.ForeignKey('controls.id'), primary_key=True),
        sa.Column('key', sa.Text(), primary_key=True),
        *[sa.Column(field, sa.Text(), nullable=False) for field in ('model', 'condition', 'variant')])


def downgrade() -> None:
    op.drop_table('submissions')
    op.drop_table('evidence')
