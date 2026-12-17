"""CRUD de clientes."""

from datetime import datetime, timezone
from typing import Annotated, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_superuser, get_current_user
from app.db.session import get_db
from app.models.cliente import Cliente
from app.schemas.cliente import ClienteCreate, ClienteResponse, ClienteUpdate
from app.services.log import log_evento

router = APIRouter()


async def _get(db: AsyncSession, cliente_id: UUID) -> Cliente:
    res = await db.execute(select(Cliente).where(Cliente.id == cliente_id, Cliente.deleted_at.is_(None)))
    c = res.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Cliente nao encontrado")
    return c


async def _conflicting(db: AsyncSession, cnpj: str | None, email: str | None, exclude_id: UUID | None = None):
    conds = []
    if cnpj:
        conds.append(Cliente.cnpj == cnpj)
    if email:
        conds.append(Cliente.email == email)
    if not conds:
        return None
    q = select(Cliente).where(*conds, Cliente.deleted_at.is_(None))
    if exclude_id:
        q = q.where(Cliente.id != exclude_id)
    return (await db.execute(q)).scalar_one_or_none()


@router.get("", response_model=List[ClienteResponse])
async def list_clientes(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(50, le=200),
    offset: int = 0,
):
    """Lista clientes ativos."""
    res = await db.execute(
        select(Cliente).where(Cliente.deleted_at.is_(None)).order_by(Cliente.razao_social).limit(limit).offset(offset)
    )
    return list(res.scalars().all())


@router.post("", response_model=ClienteResponse, status_code=status.HTTP_201_CREATED)
async def create_cliente(
    body: ClienteCreate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Cria um cliente."""
    if await _conflicting(db, body.cnpj, body.email):
        raise HTTPException(status_code=409, detail="CNPJ ou email ja cadastrado")
    c = Cliente(**body.model_dump())
    db.add(c)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="CNPJ ou email ja cadastrado")
    await db.refresh(c)
    await log_evento(db, tipo="cliente", entidade="cliente", entidade_id=c.id, acao="CRIAR", detalhe=c.razao_social, usuario_id=UUID(payload["sub"]))
    await db.commit()
    return c


@router.get("/{cliente_id}", response_model=ClienteResponse)
async def get_cliente(
    cliente_id: UUID,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Busca um cliente por id."""
    return await _get(db, cliente_id)


@router.patch("/{cliente_id}", response_model=ClienteResponse)
async def update_cliente(
    cliente_id: UUID,
    body: ClienteUpdate,
    payload: Annotated[dict, Depends(get_current_superuser)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Atualiza um cliente (parcial, somente superusuario)."""
    c = await _get(db, cliente_id)
    data = body.model_dump(exclude_unset=True)
    if not data:
        return c
    if await _conflicting(db, data.get("cnpj"), data.get("email"), exclude_id=cliente_id):
        raise HTTPException(status_code=409, detail="CNPJ ou email ja cadastrado")
    for k, v in data.items():
        setattr(c, k, v)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="CNPJ ou email ja cadastrado")
    await db.refresh(c)
    await log_evento(db, tipo="cliente", entidade="cliente", entidade_id=c.id, acao="ATUALIZAR", detalhe=c.razao_social, usuario_id=UUID(payload["sub"]))
    await db.commit()
    return c


@router.delete("/{cliente_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cliente(
    cliente_id: UUID,
    payload: Annotated[dict, Depends(get_current_superuser)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Soft delete de cliente (somente superusuario)."""
    c = await _get(db, cliente_id)
    c.deleted_at = datetime.now(timezone.utc)
    await log_evento(db, tipo="cliente", entidade="cliente", entidade_id=c.id, acao="EXCLUIR", detalhe=c.razao_social, usuario_id=UUID(payload["sub"]))
    await db.commit()
    return None