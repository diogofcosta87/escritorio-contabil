"""Financeiro - contas a pagar (pagamentos) com resumo de vencimentos.

Fluxo (PDF): chegou boleto/fatura -> extracao (IA, quando houver) -> registro ->
conferencia humana em valor/data -> pagamento (so humano). Aqui: registro e
conferencia; o pagamento em si e acao do responsavel.
"""

from datetime import date, datetime, timezone
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_superuser, get_current_user
from app.db.session import get_db
from app.models.evento import Evento
from app.models.pagamento import Pagamento
from app.schemas.cobranca import EventoResponse
from app.schemas.pagamento import PagamentoCreate, PagamentoResponse, PagamentoUpdate, normalizar_status
from app.services.log import log_evento

router = APIRouter()


def _degrau(dias: int) -> str:
    if dias < 0:
        if dias <= -10:
            return "Atrasado D+10"
        if dias <= -5:
            return "Atrasado D+5"
        return "Atrasado D+1"
    if dias == 0:
        return "Vence hoje"
    if dias <= 7:
        return "Vence em D-7"
    if dias <= 30:
        return "Vence em D-30"
    return "Vence depois de D-30"


async def _get(db: AsyncSession, pid: UUID) -> Pagamento:
    res = await db.execute(select(Pagamento).where(Pagamento.id == pid, Pagamento.deleted_at.is_(None)))
    p = res.scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=404, detail="Pagamento nao encontrado")
    return p


def _resp(p: Pagamento) -> PagamentoResponse:
    dias = (p.data_vencimento - date.today()).days
    return PagamentoResponse(
        id=p.id,
        descricao=p.descricao,
        valor=float(p.valor),
        data_vencimento=p.data_vencimento,
        status=p.status,
        data_pagamento=p.data_pagamento,
        observacoes=p.observacoes,
        dias_para_vencimento=dias,
        degrau=_degrau(dias) if str(p.status).upper() != "PAGO" else "Pago",
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


@router.get("/regua", tags=["financeiro"])
async def regua_pagamentos(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Resumo de vencimentos a pagar (nao inclui pagos)."""
    res = await db.execute(select(Pagamento).where(Pagamento.deleted_at.is_(None)))
    itens = res.scalars().all()
    por_degrau: dict[str, float] = {}
    total_pendente = 0.0
    atrasado = 0.0
    lista = []
    for p in itens:
        r = _resp(p)
        if str(r.status).upper() == "PAGO":
            continue
        if r.dias_para_vencimento is not None and r.dias_para_vencimento < 0:
            atrasado += float(p.valor)
        total_pendente += float(p.valor)
        por_degrau[r.degrau] = por_degrau.get(r.degrau, 0.0) + float(p.valor)
        lista.append(r)
    lista.sort(key=lambda x: (x.dias_para_vencimento if x.dias_para_vencimento is not None else 0))
    return {
        "hoje": date.today().isoformat(),
        "resumo": {"total_pendente": round(total_pendente, 2), "total_atrasado": round(atrasado, 2), "por_degrau": por_degrau},
        "itens": lista,
    }


@router.get("", response_model=list[PagamentoResponse], tags=["financeiro"])
async def list_pagamentos(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    status: str | None = None,
    limit: int = Query(100, le=300),
    offset: int = 0,
):
    q = select(Pagamento).where(Pagamento.deleted_at.is_(None))
    if status:
        status = normalizar_status(status)
        q = q.where(Pagamento.status == status)
    q = q.order_by(Pagamento.data_vencimento).limit(limit).offset(offset)
    return [_resp(p) for p in (await db.execute(q)).scalars().all()]


@router.post("", response_model=PagamentoResponse, status_code=status.HTTP_201_CREATED, tags=["financeiro"])
async def create_pagamento(
    body: PagamentoCreate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    p = Pagamento(**body.model_dump(), status="PENDENTE", created_by=UUID(payload["sub"]))
    db.add(p)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Nao foi possivel criar")
    await log_evento(
        db, tipo="financeiro", entidade="pagamento", entidade_id=p.id,
        acao="CRIAR", detalhe=f"{body.descricao} R$ {body.valor} venc {body.data_vencimento}",
        usuario_id=UUID(payload["sub"]),
    )
    await db.commit()
    return _resp(await _get(db, p.id))


@router.patch("/{pagamento_id}", response_model=PagamentoResponse, tags=["financeiro"])
async def update_pagamento(
    pagamento_id: UUID,
    body: PagamentoUpdate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    p = await _get(db, pagamento_id)
    data = body.model_dump(exclude_unset=True)
    if not data:
        return _resp(p)
    if data.get("status") == "PAGO" and p.data_pagamento is None:
        data["data_pagamento"] = date.today()
    for k, v in data.items():
        setattr(p, k, v)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Nao foi possivel atualizar")
    acao = "PAGAR" if data.get("status") == "PAGO" else ("CONFERIR" if data.get("status") == "CONFERIDO" else "ATUALIZAR")
    await log_evento(
        db, tipo="financeiro", entidade="pagamento", entidade_id=p.id,
        acao=acao, detalhe=f"status={p.status}", usuario_id=UUID(payload["sub"]),
    )
    await db.commit()
    return _resp(await _get(db, pagamento_id))


@router.delete("/{pagamento_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["financeiro"])
async def delete_pagamento(
    pagamento_id: UUID,
    payload: Annotated[dict, Depends(get_current_superuser)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    p = await _get(db, pagamento_id)
    p.deleted_at = datetime.now(timezone.utc)
    await log_evento(
        db, tipo="financeiro", entidade="pagamento", entidade_id=p.id,
        acao="EXCLUIR", detalhe=p.descricao, usuario_id=UUID(payload["sub"]),
    )
    await db.commit()
    return None


@router.get("/eventos", response_model=list[EventoResponse], tags=["financeiro"])
async def list_eventos_pag(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(100, le=300),
    offset: int = 0,
):
    q = select(Evento).order_by(Evento.created_at.desc()).limit(limit).offset(offset)
    return (await db.execute(q)).scalars().all()