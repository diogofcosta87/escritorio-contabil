"""Revision 0006: documentos (upload + extracao/IA).

Revision ID: 0006
Revises: 0005? (ultima aplicada: 0004)
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mssql

revision = "0006"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "documentos",
        sa.Column("id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("cliente_id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("tipo", sa.String(length=50), nullable=True),
        sa.Column("arquivo_original", sa.String(length=500), nullable=False),
        sa.Column("arquivo_path", sa.String(length=500), nullable=False),
        sa.Column("mime", sa.String(length=200), nullable=True),
        sa.Column("tamanho", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("texto_extraido", sa.Text(), nullable=True),
        sa.Column("dados_estruturados", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="RECEBIDO"),
        sa.Column("ia_status", sa.String(length=20), nullable=True),
        sa.Column("ia_erro", sa.Text(), nullable=True),
        sa.Column("integracao_id", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("updated_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.PrimaryKeyConstraint("id", name="pk_documentos"),
        sa.ForeignKeyConstraint(["cliente_id"], ["clientes.id"], ondelete="CASCADE", name="fk_documentos_cliente"),
        sa.ForeignKeyConstraint(["integracao_id"], ["integracoes_ia.id"], ondelete="SET NULL", name="fk_documentos_integracao"),
    )
    op.create_index("ix_documentos_cliente", "documentos", ["cliente_id"])


def downgrade() -> None:
    op.drop_table("documentos")