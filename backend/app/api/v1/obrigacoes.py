"""CRUD de obrigacoes (contas a pagar/receber)."""

from datetime import date, datetime, timezone
from typing import Annotated, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.cliente import Cliente
from app.models.rascunho import Rascunho
from app.agents import AGENTES_OBRIGACAO
from app.models.obrigacao import Obrigacao
from app.schemas.obrigacao import ObrigacaoCreate, ObrigacaoResponse, ObrigacaoUpdate
from app.services.log import log_evento

router = APIRouter()


async def _get(db: AsyncSession, obrigacao_id: UUID) -> Obrigacao:
    res = await db.execute(select(Obrigacao).where(Obrigacao.id == obrigacao_id, Obrigacao.deleted_at.is_(None)))
    o = res.scalar_one_or_none()
    if not o:
        raise HTTPException(status_code=404, detail="Obrigacao nao encontrada")
    return o


async def _cliente_existe(db: AsyncSession, cliente_id: UUID) -> bool:
    res = await db.execute(select(Cliente.id).where(Cliente.id == cliente_id, Cliente.deleted_at.is_(None)))
    return res.scalar_one_or_none() is not None


async def _to_response(db: AsyncSession, o: Obrigacao) -> ObrigacaoResponse:
    res = await db.execute(select(Cliente.razao_social).where(Cliente.id == o.cliente_id))
    nome = res.scalar_one_or_none() or None
    return ObrigacaoResponse(
        id=o.id,
        cliente_id=o.cliente_id,
        tipo=o.tipo,
        descricao=o.descricao,
        setor_responsavel=o.setor_responsavel,
        data_competencia=o.data_competencia,
        data_vencimento=o.data_vencimento,
        data_conclusao=o.data_conclusao,
        periodicidade=o.periodicidade,
        numero_parcela=o.numero_parcela,
        total_parcelas=o.total_parcelas,
        status=o.status,
        responsavel_id=o.responsavel_id,
        valor=float(o.valor) if o.valor is not None else None,
        valor_pago=float(o.valor_pago),
        observacoes=o.observacoes,
        tags=o.tags,
        cliente_nome=nome,
        created_at=o.created_at,
        updated_at=o.updated_at,
    )


@router.get("", response_model=List[ObrigacaoResponse], tags=["obrigacoes"])
async def list_obrigacoes(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    cliente_id: UUID | None = None,
    setor_responsavel: str | None = None,
    status: str | None = None,
    tipo: str | None = None,
    vencimento_de: date | None = None,
    vencimento_ate: date | None = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
):
    """Lista obrigacoes ativas, com filtros opcionais."""
    q = select(Obrigacao).where(Obrigacao.deleted_at.is_(None))
    if cliente_id:
        q = q.where(Obrigacao.cliente_id == cliente_id)
    if setor_responsavel:
        q = q.where(Obrigacao.setor_responsavel == setor_responsavel)
    if status:
        q = q.where(Obrigacao.status == status)
    if tipo:
        q = q.where(Obrigacao.tipo == tipo)
    if vencimento_de:
        q = q.where(Obrigacao.data_vencimento >= vencimento_de)
    if vencimento_ate:
        q = q.where(Obrigacao.data_vencimento <= vencimento_ate)
    q = q.order_by(Obrigacao.data_vencimento).limit(limit).offset(offset)
    rows = (await db.execute(q)).scalars().all()
    return [await _to_response(db, o) for o in rows]


@router.post("", response_model=ObrigacaoResponse, status_code=status.HTTP_201_CREATED, tags=["obrigacoes"])
async def create_obrigacao(
    body: ObrigacaoCreate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Cria uma obrigacao."""
    if not await _cliente_existe(db, body.cliente_id):
        raise HTTPException(status_code=404, detail="Cliente nao encontrado")
    o = Obrigacao(**body.model_dump())
    db.add(o)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Nao foi possivel criar a obrigacao")
    await log_evento(db, tipo="obrigacao", entidade="obrigacao", entidade_id=o.id, acao="CRIAR", detalhe=o.descricao, usuario_id=UUID(payload["sub"]))
    await db.commit()
    return await _to_response(db, await _get(db, o.id))


@router.get("/regua", tags=["obrigacoes"])
async def regua_obrigacoes(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Régua por setor: obrigacoes pendentes com o rascunho (status) correspondente."""
    hoje = date.today()
    setores = list(AGENTES_OBRIGACAO.keys())
    rows = (await db.execute(select(Obrigacao).where(
        Obrigacao.deleted_at.is_(None),
        Obrigacao.status == "PENDENTE",
        Obrigacao.setor_responsavel.in_(setores),
    ))).scalars().all()
    out = []
    for o in rows:
        r = (await db.execute(select(Rascunho).where(
            Rascunho.obrigacao_id == o.id,
            Rascunho.status.in_(["PENDENTE_APROVACAO", "APROVADO"]),
        ))).scalar_one_or_none()
        out.append({
            "setor": o.setor_responsavel,
            "id": str(o.id),
            "descricao": o.descricao,
            "vencimento": o.data_vencimento.isoformat(),
            "dias": (o.data_vencimento - hoje).days,
            "rascunho": ({"id": str(r.id), "status": r.status, "texto_ia": r.texto_ia} if r else None),
        })
    return out


@router.get("/{obrigacao_id}", response_model=ObrigacaoResponse, tags=["obrigacoes"])
async def get_obrigacao(
    obrigacao_id: UUID,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Busca uma obrigacao por id."""
    return await _to_response(db, await _get(db, obrigacao_id))


@router.patch("/{obrigacao_id}", response_model=ObrigacaoResponse, tags=["obrigacoes"])
async def update_obrigacao(
    obrigacao_id: UUID,
    body: ObrigacaoUpdate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Atualiza uma obrigacao (parcial)."""
    o = await _get(db, obrigacao_id)
    data = body.model_dump(exclude_unset=True)
    if not data:
        return await _to_response(db, o)
    if "cliente_id" in data and not await _cliente_existe(db, data["cliente_id"]):
        raise HTTPException(status_code=404, detail="Cliente nao encontrado")
    for k, v in data.items():
        setattr(o, k, v)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Nao foi possivel atualizar")
    acao = "CONCLUIR" if data.get("status") == "CONCLUIDO" else "ATUALIZAR"
    await log_evento(db, tipo="obrigacao", entidade="obrigacao", entidade_id=o.id, acao=acao, detalhe=o.descricao, usuario_id=UUID(payload["sub"]))
    await db.commit()
    return await _to_response(db, await _get(db, obrigacao_id))


@router.delete("/{obrigacao_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["obrigacoes"])
async def delete_obrigacao(
    obrigacao_id: UUID,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Soft delete de obrigacao."""
    o = await _get(db, obrigacao_id)
    o.deleted_at = datetime.now(timezone.utc)
    await log_evento(db, tipo="obrigacao", entidade="obrigacao", entidade_id=o.id, acao="EXCLUIR", detalhe=o.descricao, usuario_id=UUID(payload["sub"]))
    await db.commit()
    return None