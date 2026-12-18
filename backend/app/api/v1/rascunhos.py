"""Rascunhos para aprovacao humana (criar, listar, aprovar/recusar)."""

from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_superuser, get_current_user
from app.db.session import get_db
from app.models.rascunho import Rascunho
from app.services.log import log_evento

router = APIRouter()


class RascunhoCreate(BaseModel):
    tipo: str = "mensagem"
    cobranca_id: UUID | None = None
    cliente: str
    canal: str | None = None
    degrau: str | None = None
    texto: str
    texto_ia: bool = False
    documento_id: UUID | None = None


class RascunhoResponse(BaseModel):
    id: UUID
    tipo: str
    cobranca_id: UUID | None
    obrigacao_id: UUID | None
    cliente: str
    canal: str | None
    degrau: str | None
    texto: str
    status: str
    enviado: bool
    texto_ia: bool
    documento_id: UUID | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


async def _get(db: AsyncSession, rid: UUID) -> Rascunho:
    r = (await db.execute(select(Rascunho).where(Rascunho.id == rid))).scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=404, detail="Rascunho nao encontrado")
    return r


@router.post("", response_model=RascunhoResponse, status_code=status.HTTP_201_CREATED, tags=["aprovacoes"])
async def criar_rascunho(
    body: RascunhoCreate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    r = Rascunho(
        tipo=body.tipo, cobranca_id=body.cobranca_id, cliente=body.cliente,
        canal=body.canal, degrau=body.degrau, texto=body.texto,
        status="PENDENTE_APROVACAO", enviado=False, created_by=UUID(payload["sub"]),
    )
    db.add(r)
    await db.commit()
    await db.refresh(r)
    await log_evento(db, tipo="aprovacao", entidade="rascunho", entidade_id=r.id, acao="CRIAR",
                    detalhe=f"status={r.status} cliente={r.cliente}", usuario_id=UUID(payload["sub"]))
    await db.commit()
    return r


@router.get("", response_model=list[RascunhoResponse], tags=["aprovacoes"])
async def listar_rascunhos(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    status: str | None = None,
    limit: int = Query(100, le=300),
    offset: int = 0,
):
    q = select(Rascunho)
    if status:
        q = q.where(Rascunho.status == status)
    q = q.order_by(Rascunho.created_at.desc()).limit(limit).offset(offset)
    return (await db.execute(q)).scalars().all()


@router.post("/{rid}/aprovar", response_model=RascunhoResponse, tags=["aprovacoes"])
async def aprovar_rascunho(
    rid: UUID,
    payload: Annotated[dict, Depends(get_current_superuser)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    r = await _get(db, rid)
    r.status = "APROVADO"
    r.aprovado_em = datetime.now(timezone.utc)
    r.aprovado_por = UUID(payload["sub"])
    await log_evento(db, tipo="aprovacao", entidade="rascunho", entidade_id=r.id, acao="APROVAR",
                    detalhe="rascunho aprovado", usuario_id=UUID(payload["sub"]))
    await db.commit()
    return r


@router.post("/{rid}/recusar", response_model=RascunhoResponse, tags=["aprovacoes"])
async def recusar_rascunho(
    rid: UUID,
    payload: Annotated[dict, Depends(get_current_superuser)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    r = await _get(db, rid)
    r.status = "RECUSADO"
    r.aprovado_em = datetime.now(timezone.utc)
    r.aprovado_por = UUID(payload["sub"])
    await log_evento(db, tipo="aprovacao", entidade="rascunho", entidade_id=r.id, acao="RECUSAR",
                    detalhe="rascunho recusado", usuario_id=UUID(payload["sub"]))
    await db.commit()
    return r