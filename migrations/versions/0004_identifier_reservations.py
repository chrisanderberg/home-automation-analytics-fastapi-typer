"""Keep identifiers deleted through definition management reserved."""
from alembic import op
import sqlalchemy as sa

revision = '0004'
down_revision = '0003'


def upgrade() -> None:
    op.create_table('identifier_reservations',
        sa.Column('kind', sa.Text(), primary_key=True),
        sa.Column('scope', sa.Text(), primary_key=True),
        sa.Column('identifier', sa.Text(), primary_key=True))


def downgrade() -> None:
    op.drop_table('identifier_reservations')
