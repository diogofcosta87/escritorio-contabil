"""Modelo de Obrigacao (mapeia a tabela criada na migração 0001)."""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Obrigacao(Base, TimestampMixin):
    """Obrigacao contabil (conta a pagar/receber) de um cliente."""

    __tablename__ = "obrigacoes"

    id: Mapped[uuid.UUID] = mapped_column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    cliente_id: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER(), ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False
    )
    tipo: Mapped[str] = mapped_column(String(50), nullable=False)
    descricao: Mapped[str] = mapped_column(String(500), nullable=False)
    setor_responsavel: Mapped[str] = mapped_column(String(20), nullable=False)
    data_competencia: Mapped[date] = mapped_column(Date, nullable=False)
    data_vencimento: Mapped[date] = mapped_column(Date, nullable=False)
    data_conclusao: Mapped[date | None] = mapped_column(Date, nullable=True)
    periodicidade: Mapped[str] = mapped_column(String(20), nullable=False, server_default="MENSAL")
    numero_parcela: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    total_parcelas: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="PENDENTE")
    responsavel_id: Mapped[uuid.UUID | None] = mapped_column(
        UNIQUEIDENTIFIER(), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True
    )
    valor: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    valor_pago: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    observacoes: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[str | None] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)