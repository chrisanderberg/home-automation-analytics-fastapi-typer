"""Track unresolved pre-upgrade publication independently of routine backups."""
from alembic import op

revision = '0007'
down_revision = '0006'


def upgrade() -> None:
    op.execute('ALTER TABLE backup_status ADD COLUMN protected_pending boolean NOT NULL DEFAULT false')
    op.execute('UPDATE backup_status SET protected_pending = true WHERE protected IS NOT NULL AND failed')


def downgrade() -> None:
    op.execute('ALTER TABLE backup_status DROP COLUMN protected_pending')
