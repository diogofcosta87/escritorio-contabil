"""Revision 0003: eventos (log) e cobrancas (contas a receber).

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mssql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "eventos",
        sa.Column("id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("tipo", sa.String(length=50), nullable=False),
        sa.Column("entidade", sa.String(length=50), nullable=False),
        sa.Column("entidade_id", sa.String(length=100), nullable=True),
        sa.Column("acao", sa.String(length=100), nullable=False),
        sa.Column("detalhe", sa.Text(), nullable=True),
        sa.Column("usuario_id", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.PrimaryKeyConstraint("id", name="pk_eventos"),
    )
    op.create_index("ix_eventos_criado", "eventos", ["created_at"])

    op.create_table(
        "cobrancas",
        sa.Column("id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("cliente_id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("descricao", sa.String(length=500), nullable=False),
        sa.Column("valor", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("data_vencimento", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="PENDENTE"),
        sa.Column("data_pagamento", sa.Date(), nullable=True),
        sa.Column("canal", sa.String(length=20), nullable=True),
        sa.Column("observacoes", sa.Text(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("updated_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.PrimaryKeyConstraint("id", name="pk_cobrancas"),
        sa.ForeignKeyConstraint(["cliente_id"], ["clientes.id"], ondelete="CASCADE", name="fk_cobrancas_cliente"),
    )
    op.create_index("ix_cobrancas_cliente", "cobrancas", ["cliente_id"])
    op.create_index("ix_cobrancas_status", "cobrancas", ["status"])


def downgrade() -> None:
    op.drop_table("cobrancas")
    op.drop_table("eventos")