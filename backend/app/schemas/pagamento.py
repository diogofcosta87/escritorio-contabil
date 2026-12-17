"""Schemas de pagamento (contas a pagar)."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


class PagamentoBase(BaseModel):
    descricao: str
    valor: float
    data_vencimento: date
    observacoes: str | None = None


class PagamentoCreate(PagamentoBase):
    pass


STATUS_VALIDOS = {"PENDENTE", "PAGO", "PARCIAL", "CANCELADO", "ATRASADO"}
_STATUS_ALIASES = {"PAGADO": "PAGO", "RECEBIDO": "PAGO", "ABERTO": "PENDENTE", "PAGA": "PAGO"}


def normalizar_status(val: str | None) -> str | None:
    if val is None:
        return None
    v = str(val).strip().upper()
    v = _STATUS_ALIASES.get(v, v)
    if v not in STATUS_VALIDOS:
        raise ValueError(f"Status invalido: {val}")
    return v


class PagamentoUpdate(BaseModel):
    descricao: str | None = None
    valor: float | None = None
    data_vencimento: date | None = None
    status: str | None = None
    data_pagamento: date | None = None
    observacoes: str | None = None

    @field_validator("status")
    @classmethod
    def _norm_status(cls, v):
        return normalizar_status(v)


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