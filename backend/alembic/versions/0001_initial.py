"""Initial migration - cria tabelas base do sistema."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("username", sa.String(50), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("nome_completo", sa.String(255), nullable=False),
        sa.Column("perfil", sa.String(20), nullable=False, server_default="ATENDIMENTO"),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("superuser", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("ultimo_login", sa.DateTime(timezone=True), nullable=True),
        sa.Column("timezone", sa.String(50), nullable=False, server_default="America/Sao_Paulo"),
        sa.Column("notificacoes_email", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notificacoes_whatsapp", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("updated_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_usuarios"),
        sa.UniqueConstraint("username", name="uq_usuarios_username"),
        sa.UniqueConstraint("email", name="uq_usuarios_email"),
    )
    op.create_index("ix_usuarios_perfil_ativo", "usuarios", ["perfil", "ativo"])

    op.create_table(
        "clientes",
        sa.Column("id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("razao_social", sa.String(255), nullable=False),
        sa.Column("nome_fantasia", sa.String(255), nullable=True),
        sa.Column("cnpj", sa.String(18), nullable=False),
        sa.Column("inscricao_estadual", sa.String(20), nullable=True),
        sa.Column("inscricao_municipal", sa.String(20), nullable=True),
        sa.Column("regime_tributario", sa.String(30), nullable=False, server_default="SIMPLES_NACIONAL"),
        sa.Column("status", sa.String(20), nullable=False, server_default="EM_ONBOARDING"),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("telefone", sa.String(20), nullable=True),
        sa.Column("celular", sa.String(20), nullable=True),
        sa.Column("cep", sa.String(9), nullable=True),
        sa.Column("logradouro", sa.String(255), nullable=True),
        sa.Column("numero", sa.String(20), nullable=True),
        sa.Column("complemento", sa.String(100), nullable=True),
        sa.Column("bairro", sa.String(100), nullable=True),
        sa.Column("cidade", sa.String(100), nullable=True),
        sa.Column("uf", sa.String(2), nullable=True),
        sa.Column("data_abertura", sa.Date(), nullable=True),
        sa.Column("data_inicio_atividades", sa.Date(), nullable=True),
        sa.Column("vencimento_honorario_dia", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("valor_honorario_mensal", sa.Numeric(12, 2), nullable=True),
        sa.Column("observacoes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("updated_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_clientes"),
        sa.UniqueConstraint("cnpj", name="uq_clientes_cnpj"),
        sa.UniqueConstraint("email", name="uq_clientes_email"),
    )
    op.create_index("ix_clientes_razao_social", "clientes", ["razao_social"])
    op.create_index("ix_clientes_status_regime", "clientes", ["status", "regime_tributario"])

    op.create_table(
        "usuario_clientes",
        sa.Column("usuario_id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("cliente_id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["cliente_id"], ["clientes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("usuario_id", "cliente_id", name="pk_usuario_clientes"),
    )

    op.create_table(
        "contratos",
        sa.Column("id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("cliente_id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("numero", sa.String(50), nullable=False),
        sa.Column("descricao", sa.String(500), nullable=False),
        sa.Column("data_inicio", sa.Date(), nullable=False),
        sa.Column("data_fim", sa.Date(), nullable=True),
        sa.Column("renovacao_automatica", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("valor_mensal", sa.Numeric(12, 2), nullable=False),
        sa.Column("dia_vencimento", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("forma_pagamento", sa.String(50), nullable=False, server_default="BOLETO"),
        sa.Column("status", sa.String(20), nullable=False, server_default="RASCUNHO"),
        sa.Column("arquivo_caminho", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("updated_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_contratos"),
        sa.UniqueConstraint("numero", name="uq_contratos_numero"),
        sa.ForeignKeyConstraint(["cliente_id"], ["clientes.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_contratos_cliente_status", "contratos", ["cliente_id", "status"])
    op.create_index("ix_contratos_vigencia", "contratos", ["data_inicio", "data_fim"])

    op.create_table(
        "obrigacoes",
        sa.Column("id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("cliente_id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("tipo", sa.String(50), nullable=False),
        sa.Column("descricao", sa.String(500), nullable=False),
        sa.Column("setor_responsavel", sa.String(20), nullable=False),
        sa.Column("data_competencia", sa.Date(), nullable=False),
        sa.Column("data_vencimento", sa.Date(), nullable=False),
        sa.Column("data_conclusao", sa.Date(), nullable=True),
        sa.Column("periodicidade", sa.String(20), nullable=False, server_default="MENSAL"),
        sa.Column("numero_parcela", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("total_parcelas", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(20), nullable=False, server_default="PENDENTE"),
        sa.Column("responsavel_id", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("valor", sa.Numeric(14, 2), nullable=True),
        sa.Column("valor_pago", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("observacoes", sa.Text(), nullable=True),
        sa.Column("tags", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("updated_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_obrigacoes"),
        sa.ForeignKeyConstraint(["cliente_id"], ["clientes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["responsavel_id"], ["usuarios.id"], ondelete="SET NULL"),
        sa.CheckConstraint("data_vencimento >= data_competencia", name="ck_obrigacoes_vencimento_apos_competencia"),
    )
    op.create_index("ix_obrigacoes_cliente_vencimento", "obrigacoes", ["cliente_id", "data_vencimento"])
    op.create_index("ix_obrigacoes_setor_status", "obrigacoes", ["setor_responsavel", "status"])
    op.create_index("ix_obrigacoes_vencimento_status", "obrigacoes", ["data_vencimento", "status"])

    op.create_table(
        "documentos",
        sa.Column("id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("cliente_id", mssql.UNIQUEIDENTIFIER(), nullable=False),
        sa.Column("obrigacao_id", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("nome_original", sa.String(255), nullable=False),
        sa.Column("caminho_arquivo", sa.String(500), nullable=False),
        sa.Column("hash_arquivo", sa.String(64), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("tamanho_bytes", sa.BigInteger(), nullable=False),
        sa.Column("tipo", sa.String(50), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="RECEBIDO"),
        sa.Column("dados_extraidos", sa.Text(), nullable=True),
        sa.Column("texto_extraido", sa.Text(), nullable=True),
        sa.Column("confianca_ia", sa.Float(), nullable=True),
        sa.Column("processado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("erro_processamento", sa.Text(), nullable=True),
        sa.Column("tentativas_processamento", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("SYSUTCDATETIME()")),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("updated_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_documentos"),
        sa.UniqueConstraint("hash_arquivo", name="uq_documentos_hash"),
        sa.ForeignKeyConstraint(["cliente_id"], ["clientes.id"], ondelete="NO ACTION"),
        sa.ForeignKeyConstraint(["obrigacao_id"], ["obrigacoes.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_documentos_cliente_tipo", "documentos", ["cliente_id", "tipo"])
    op.create_index("ix_documentos_obrigacao", "documentos", ["obrigacao_id"])
    op.create_index("ix_documentos_status_criado", "documentos", ["status", "created_at"])


def downgrade() -> None:
    op.drop_table("documentos")
    op.drop_table("obrigacoes")
    op.drop_table("contratos")
    op.drop_table("usuario_clientes")
    op.drop_table("clientes")
    op.drop_table("usuarios")