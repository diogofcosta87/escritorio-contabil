"""integracao global (sistema/oficina)

Revision ID: 0009
Revises: 0008
Add Column: integracoes_ia.is_global
"""
from alembic import op
import sqlalchemy as sa

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # idempotente: a coluna pode ter existido via DDL manual (antes da migração)
    bind = op.get_bind()
    existe = bind.execute(
        sa.text("SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('integracoes_ia') AND name = 'is_global'")
    ).scalar()
    if not existe:
        op.add_column(
            "integracoes_ia",
            sa.Column("is_global", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        )


def downgrade() -> None:
    op.drop_column("integracoes_ia", "is_global")
