"""Schemas de obrigacoes (Pydantic)."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


class ObrigacaoBase(BaseModel):
    cliente_id: UUID
    tipo: str
    descricao: str
    setor_responsavel: str
    data_competencia: date
    data_vencimento: date
    periodicidade: str = "MENSAL"
    numero_parcela: int = 1
    total_parcelas: int = 1
    status: str = "PENDENTE"
    responsavel_id: UUID | None = None
    valor: float | None = None
    observacoes: str | None = None
    tags: str | None = None

    @field_validator("data_vencimento")
    @classmethod
    def vencimento_apos_competencia(cls, v: date, info):
        comp = info.data.get("data_competencia")
        if comp and v < comp:
            raise ValueError("data_vencimento deve ser >= data_competencia")
        return v


class ObrigacaoCreate(ObrigacaoBase):
    pass


class ObrigacaoUpdate(BaseModel):
    cliente_id: UUID | None = None
    tipo: str | None = None
    descricao: str | None = None
    setor_responsavel: str | None = None
    data_competencia: date | None = None
    data_vencimento: date | None = None
    periodicidade: str | None = None
    numero_parcela: int | None = None
    total_parcelas: int | None = None
    status: str | None = None
    responsavel_id: UUID | None = None
    valor: float | None = None
    observacoes: str | None = None
    tags: str | None = None
    data_conclusao: date | None = None

    @field_validator("data_vencimento")
    @classmethod
    def vencimento_apos_competencia(cls, v: date | None, info):
        comp = info.data.get("data_competencia")
        if comp and v is not None and v < comp:
            raise ValueError("data_vencimento deve ser >= data_competencia")
        return v


class ObrigacaoResponse(ObrigacaoBase):
    id: UUID
    data_conclusao: date | None = None
    valor_pago: float = 0
    cliente_nome: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)