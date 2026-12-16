"""Schemas de integracao de IA (Pydantic)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

PROVIDERS = {"claude", "gpt", "gemini"}


class IntegracaoBase(BaseModel):
    provider: str
    api_key: str
    model: str | None = None
    base_url: str | None = None


class IntegracaoCreate(IntegracaoBase):
    aceite_termos: bool

    @field_validator("provider")
    @classmethod
    def provider_ok(cls, v: str) -> str:
        if v.lower() not in PROVIDERS:
            raise ValueError("provider deve ser uma de: claude, gpt, gemini")
        return v.lower()

    @field_validator("api_key")
    @classmethod
    def key_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Informe a chave da API")
        return v.strip()

    @field_validator("aceite_termos")
    @classmethod
    def aceite(cls, v: bool) -> bool:
        if v is not True:
            raise ValueError("Voce deve aceitar os termos de exposicao de dados para integrar a IA")
        return v


class IntegracaoUpdate(BaseModel):
    provider: str | None = None
    api_key: str | None = None
    model: str | None = None
    base_url: str | None = None
    aceite_termos: bool

    @field_validator("provider")
    @classmethod
    def provider_ok(cls, v: str | None) -> str | None:
        if v is not None and v.lower() not in PROVIDERS:
            raise ValueError("provider deve ser uma de: claude, gpt, gemini")
        return v.lower() if v is not None else None

    @field_validator("aceite_termos")
    @classmethod
    def aceite(cls, v: bool) -> bool:
        if v is not True:
            raise ValueError("Voce deve aceitar os termos de exposicao de dados para editar a integracao")
        return v


class IntegracaoResponse(BaseModel):
    id: UUID
    provider: str
    model: str | None = None
    base_url: str | None = None
    is_active: bool = True
    aceite_termos: bool
    aceite_em: datetime | None = None
    aceite_por: UUID | None = None
    api_key_masked: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)