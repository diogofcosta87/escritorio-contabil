"""Schemas de cobranca (contas a receber)."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


class CobrancaBase(BaseModel):
    cliente_id: UUID
    descricao: str
    valor: float
    data_vencimento: date
    canal: str | None = None
    observacoes: str | None = None


class CobrancaCreate(CobrancaBase):
    pass


class CobrancaUpdate(BaseModel):
    descricao: str | None = None
    valor: float | None = None
    data_vencimento: date | None = None
    status: str | None = None
    data_pagamento: date | None = None
    canal: str | None = None
    observacoes: str | None = None


class CobrancaResponse(BaseModel):
    id: UUID
    cliente_id: UUID
    cliente_nome: str | None = None
    descricao: str
    valor: float
    data_vencimento: date
    status: str
    data_pagamento: date | None = None
    canal: str | None = None
    observacoes: str | None = None
    dias_para_vencimento: int | None = None
    degrau: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EventoResponse(BaseModel):
    id: UUID
    tipo: str
    entidade: str
    entidade_id: str | None = None
    acao: str
    detalhe: str | None = None
    usuario_id: UUID | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)