"""Financeiro - contas a receber (cobrancas) com regua de cobranca.

Fluxo (PDF, Agente Financeiro): vencimento -> degrau D-3/D+1/D+5/D+10 ->
conferencia de pagamento -> resumo. Nunca cobra quem ja pagou (status PAGO).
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
from app.models.cliente import Cliente
from app.models.cobranca import Cobranca
from app.models.evento import Evento
from app.schemas.cobranca import CobrancaCreate, CobrancaResponse, CobrancaUpdate, EventoResponse, normalizar_status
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
    if dias <= 3:
        return "Revisa D-3"
    if dias <= 7:
        return "Revisa D-7"
    return "Revisa D-30"


async def _get(db: AsyncSession, cid: UUID) -> Cobranca:
    res = await db.execute(select(Cobranca).where(Cobranca.id == cid, Cobranca.deleted_at.is_(None)))
    c = res.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Cobranca nao encontrada")
    return c


async def _cliente_nome(db: AsyncSession, cliente_id: UUID) -> Optional[str]:
    res = await db.execute(select(Cliente.razao_social).where(Cliente.id == cliente_id))
    return res.scalar_one_or_none()


def _resp(db, c: Cobranca) -> CobrancaResponse:
    hoje = date.today()
    dias = (c.data_vencimento - hoje).days
    return CobrancaResponse(
        id=c.id,
        cliente_id=c.cliente_id,
        cliente_nome=None,  # preenchido pelo chamador quando houver join
        descricao=c.descricao,
        valor=float(c.valor),
        data_vencimento=c.data_vencimento,
        status=c.status,
        data_pagamento=c.data_pagamento,
        canal=c.canal,
        observacoes=c.observacoes,
        dias_para_vencimento=dias,
        degrau=_degrau(dias) if str(c.status).upper() != "PAGO" else "Pago",
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


async def _to_response(db: AsyncSession, c: Cobranca) -> CobrancaResponse:
    r = _resp(db, c)
    r.cliente_nome = await _cliente_nome(db, c.cliente_id)
    return r


@router.get("/regua", tags=["financeiro"])
async def regua(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Regua de cobranca: pendentes por degrau + resumo (nao inclui pagas)."""
    hoje = date.today()
    res = await db.execute(select(Cobranca).where(Cobranca.deleted_at.is_(None)))
    itens = res.scalars().all()
    por_degrau: dict[str, float] = {}
    atrasado = 0.0
    total_pendente = 0.0
    lista = []
    for c in itens:
        r = await _to_response(db, c)
        if str(r.status).upper() == "PAGO":
            continue
        if r.dias_para_vencimento is not None and r.dias_para_vencimento < 0:
            atrasado += float(c.valor)
        total_pendente += float(c.valor)
        por_degrau[r.degrau] = por_degrau.get(r.degrau, 0.0) + float(c.valor)
        lista.append(r)
    lista.sort(key=lambda x: (x.dias_para_vencimento if x.dias_para_vencimento is not None else 0))
    return {
        "hoje": hoje.isoformat(),
        "resumo": {
            "total_pendente": round(total_pendente, 2),
            "total_atrasado": round(atrasado, 2),
            "por_degrau": por_degrau,
        },
        "itens": lista,
    }


@router.get("", response_model=list[CobrancaResponse], tags=["financeiro"])
async def list_cobrancas(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    cliente_id: UUID | None = None,
    status: str | None = None,
    limit: int = Query(100, le=300),
    offset: int = 0,
):
    q = select(Cobranca).where(Cobranca.deleted_at.is_(None))
    if cliente_id:
        q = q.where(Cobranca.cliente_id == cliente_id)
    if status:
        status = normalizar_status(status)
        q = q.where(Cobranca.status == status)
    q = q.order_by(Cobranca.data_vencimento).limit(limit).offset(offset)
    rows = (await db.execute(q)).scalars().all()
    return [await _to_response(db, c) for c in rows]


@router.post("", response_model=CobrancaResponse, status_code=status.HTTP_201_CREATED, tags=["financeiro"])
async def create_cobranca(
    body: CobrancaCreate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if not await _cliente_nome(db, body.cliente_id):
        raise HTTPException(status_code=404, detail="Cliente nao encontrado")
    c = Cobranca(**body.model_dump(), status="PENDENTE", created_by=UUID(payload["sub"]))
    db.add(c)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Nao foi possivel criar a cobranca")
    await log_evento(
        db, tipo="financeiro", entidade="cobranca", entidade_id=c.id,
        acao="CRIAR", detalhe=f"{body.descricao} R$ {body.valor} venc {body.data_vencimento}",
        usuario_id=UUID(payload["sub"]),
    )
    await db.commit()
    return await _to_response(db, await _get(db, c.id))


@router.patch("/{cobranca_id}", response_model=CobrancaResponse, tags=["financeiro"])
async def update_cobranca(
    cobranca_id: UUID,
    body: CobrancaUpdate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    c = await _get(db, cobranca_id)
    data = body.model_dump(exclude_unset=True)
    if not data:
        return await _to_response(db, c)
    if "data_pagamento" in data and data["data_pagamento"] is None and data.get("status") == "PAGO":
        data["data_pagamento"] = date.today()
    for k, v in data.items():
        setattr(c, k, v)
    if data.get("status") == "PAGO" and c.data_pagamento is None:
        c.data_pagamento = date.today()
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Nao foi possivel atualizar")
    acao = "PAGAR" if data.get("status") == "PAGO" else "ATUALIZAR"
    await log_evento(
        db, tipo="financeiro", entidade="cobranca", entidade_id=c.id,
        acao=acao, detalhe=f"status={c.status}", usuario_id=UUID(payload["sub"]),
    )
    await db.commit()
    return await _to_response(db, await _get(db, cobranca_id))


@router.delete("/{cobranca_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["financeiro"])
async def delete_cobranca(
    cobranca_id: UUID,
    payload: Annotated[dict, Depends(get_current_superuser)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    c = await _get(db, cobranca_id)
    c.deleted_at = datetime.now(timezone.utc)
    await log_evento(
        db, tipo="financeiro", entidade="cobranca", entidade_id=c.id,
        acao="EXCLUIR", detalhe=c.descricao, usuario_id=UUID(payload["sub"]),
    )
    await db.commit()
    return None


@router.get("/eventos", response_model=list[EventoResponse], tags=["financeiro"])
async def list_eventos(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(100, le=300),
    offset: int = 0,
):
    """Log de tudo (trilha de auditoria)."""
    q = select(Evento).order_by(Evento.created_at.desc()).limit(limit).offset(offset)
    return (await db.execute(q)).scalars().all()