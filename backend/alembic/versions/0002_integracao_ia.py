"""Revision 0002: tabela integracoes_ia (credenciais de IA por usuario).

Revision ID: 0002
Revises: 0001_initial
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mssql

revision = "0002"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "integracoes_ia",
        sa.Column("id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("owner_id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("provider", sa.String(length=20), nullable=False),
        sa.Column("api_key_enc", sa.String(length=1000), nullable=False),
        sa.Column("base_url", sa.String(length=500), nullable=True),
        sa.Column("model", sa.String(length=200), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("aceite_termos", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("aceite_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("aceite_por", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.PrimaryKeyConstraint("id", name="pk_integracoes_ia"),
        sa.ForeignKeyConstraint(["owner_id"], ["usuarios.id"], ondelete="CASCADE", name="fk_integracoes_ia_owner"),
    )
    op.create_index("ix_integracoes_ia_owner", "integracoes_ia", ["owner_id"])


def downgrade() -> None:
    op.drop_table("integracoes_ia")