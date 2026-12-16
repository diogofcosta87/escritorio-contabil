"""Schemas de cliente (Pydantic)."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator


class ClienteBase(BaseModel):
    razao_social: str
    cnpj: str
    email: EmailStr
    nome_fantasia: str | None = None
    inscricao_estadual: str | None = None
    inscricao_municipal: str | None = None
    regime_tributario: str = "SIMPLES_NACIONAL"
    status: str = "EM_ONBOARDING"
    telefone: str | None = None
    celular: str | None = None
    cep: str | None = None
    logradouro: str | None = None
    numero: str | None = None
    complemento: str | None = None
    bairro: str | None = None
    cidade: str | None = None
    uf: str | None = None
    data_abertura: date | None = None
    data_inicio_atividades: date | None = None
    vencimento_honorario_dia: int = 10
    valor_honorario_mensal: float | None = None
    observacoes: str | None = None

    @field_validator("cnpj")
    @classmethod
    def cnpj_digitos(cls, v: str) -> str:
        d = "".join(ch for ch in v if ch.isdigit())
        if len(d) not in (11, 14):
            raise ValueError("CNPJ deve ter 12 ou 14 digitos (com ou sem mascara)")
        return v


class ClienteCreate(ClienteBase):
    pass


class ClienteUpdate(BaseModel):
    """Campos opcionais para update parcial."""
    razao_social: str | None = None
    nome_fantasia: str | None = None
    cnpj: str | None = None
    email: EmailStr | None = None
    regime_tributario: str | None = None
    status: str | None = None
    telefone: str | None = None
    celular: str | None = None
    cep: str | None = None
    logradouro: str | None = None
    numero: str | None = None
    complemento: str | None = None
    bairro: str | None = None
    cidade: str | None = None
    uf: str | None = None
    data_abertura: date | None = None
    data_inicio_atividades: date | None = None
    vencimento_honorario_dia: int | None = None
    valor_honorario_mensal: float | None = None
    observacoes: str | None = None


class ClienteResponse(ClienteBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
