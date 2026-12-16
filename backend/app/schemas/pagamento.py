"""Schemas de pagamento (contas a pagar)."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PagamentoBase(BaseModel):
    descricao: str
    valor: float
    data_vencimento: date
    observacoes: str | None = None


class PagamentoCreate(PagamentoBase):
    pass


class PagamentoUpdate(BaseModel):
    descricao: str | None = None
    valor: float | None = None
    data_vencimento: date | None = None
    status: str | None = None
    data_pagamento: date | None = None
    observacoes: str | None = None


class PagamentoResponse(BaseModel):
    id: UUID
    descricao: str
    valor: float
    data_vencimento: date
    status: str
    data_pagamento: date | None = None
    observacoes: str | None = None
    dias_para_vencimento: int | None = None
    degrau: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)