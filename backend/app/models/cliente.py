"""Modelo de Cliente (mapeia a tabela criada na migração 0001)."""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, Integer, Numeric, String, Text
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Cliente(Base, TimestampMixin):
    """Cliente do escritório contábil."""

    __tablename__ = "clientes"

    id: Mapped[uuid.UUID] = mapped_column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    razao_social: Mapped[str] = mapped_column(String(255), nullable=False)
    nome_fantasia: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cnpj: Mapped[str] = mapped_column(String(18), nullable=False, unique=True)
    inscricao_estadual: Mapped[str | None] = mapped_column(String(20), nullable=True)
    inscricao_municipal: Mapped[str | None] = mapped_column(String(20), nullable=True)
    regime_tributario: Mapped[str] = mapped_column(String(30), nullable=False, server_default="SIMPLES_NACIONAL")
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="EM_ONBOARDING")
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    telefone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    celular: Mapped[str | None] = mapped_column(String(20), nullable=True)
    cep: Mapped[str | None] = mapped_column(String(9), nullable=True)
    logradouro: Mapped[str | None] = mapped_column(String(255), nullable=True)
    numero: Mapped[str | None] = mapped_column(String(20), nullable=True)
    complemento: Mapped[str | None] = mapped_column(String(100), nullable=True)
    bairro: Mapped[str | None] = mapped_column(String(100), nullable=True)
    cidade: Mapped[str | None] = mapped_column(String(100), nullable=True)
    uf: Mapped[str | None] = mapped_column(String(2), nullable=True)
    data_abertura: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_inicio_atividades: Mapped[date | None] = mapped_column(Date, nullable=True)
    vencimento_honorario_dia: Mapped[int] = mapped_column(Integer, nullable=False, server_default="10")
    valor_honorario_mensal: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    observacoes: Mapped[str | None] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column()
    created_by: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)