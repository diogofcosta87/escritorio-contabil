"""Cadastro de integracao de IA (claude/gpt/gemini) com ciencia de exposicao de dados."""

from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.crypto import decrypt, encrypt
from app.db.session import get_db
from app.models.integracao_ia import IntegracaoIA
from app.schemas.integracao_ia import PROVIDERS, IntegracaoCreate, IntegracaoResponse, IntegracaoUpdate

router = APIRouter()


def _owner_id(payload: dict) -> UUID:
    return UUID(payload["sub"])


async def _get_owned(db: AsyncSession, oid: UUID, owner: UUID) -> IntegracaoIA:
    res = await db.execute(select(IntegracaoIA).where(IntegracaoIA.id == oid, IntegracaoIA.owner_id == owner))
    o = res.scalar_one_or_none()
    if not o:
        raise HTTPException(status_code=404, detail="Integracao nao encontrada")
    return o


def _resp(o: IntegracaoIA) -> IntegracaoResponse:
    try:
        key = decrypt(o.api_key_enc)
        masked = "..." + key[-4:] if len(key) >= 4 else "****"
    except Exception:
        masked = None
    return IntegracaoResponse(
        id=o.id,
        provider=o.provider,
        model=o.model,
        base_url=o.base_url,
        is_active=o.is_active,
        aceite_termos=o.aceite_termos,
        aceite_em=o.aceite_em,
        aceite_por=o.aceite_por,
        api_key_masked=masked,
        created_at=o.created_at,
        updated_at=o.updated_at,
    )


@router.get("", response_model=list[IntegracaoResponse], tags=["integracoes"])
async def list_integracoes(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Lista a integracao de IA do usuario (sem expor a chave)."""
    owner = _owner_id(payload)
    res = await db.execute(select(IntegracaoIA).where(IntegracaoIA.owner_id == owner).order_by(IntegracaoIA.created_at.desc()))
    return [_resp(o) for o in res.scalars().all()]


@router.post("", response_model=IntegracaoResponse, status_code=status.HTTP_201_CREATED, tags=["integracoes"])
async def create_integracao(
    body: IntegracaoCreate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Cria (ou atualiza) a integracao de IA do usuario. Exige aceite_termos=True."""
    owner = _owner_id(payload)
    res = await db.execute(select(IntegracaoIA).where(IntegracaoIA.owner_id == owner))
    o = res.scalar_one_or_none()
    if o is None:
        o = IntegracaoIA(owner_id=owner)
        db.add(o)
    o.provider = body.provider
    o.api_key_enc = encrypt(body.api_key)
    o.model = body.model
    o.base_url = body.base_url
    o.is_active = True
    o.aceite_termos = True
    o.aceite_em = datetime.now(timezone.utc)
    o.aceite_por = owner
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Nao foi possivel salvar a integracao")
    await db.refresh(o)
    return _resp(o)


@router.patch("/{integracao_id}", response_model=IntegracaoResponse, tags=["integracoes"])
async def update_integracao(
    integracao_id: UUID,
    body: IntegracaoUpdate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Edita a integracao. Exige novo aceite_termos=True."""
    owner = _owner_id(payload)
    o = await _get_owned(db, integracao_id, owner)
    data = body.model_dump(exclude_unset=True)
    if data.get("provider"):
        o.provider = data["provider"]
    if data.get("api_key"):
        o.api_key_enc = encrypt(data["api_key"])
    if "model" in data:
        o.model = data["model"]
    if "base_url" in data:
        o.base_url = data["base_url"]
    o.aceite_termos = True
    o.aceite_em = datetime.now(timezone.utc)
    o.aceite_por = owner
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Nao foi possivel atualizar a integracao")
    await db.refresh(o)
    return _resp(o)


@router.delete("/{integracao_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["integracoes"])
async def delete_integracao(
    integracao_id: UUID,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Remove a integracao de IA do usuario."""
    owner = _owner_id(payload)
    o = await _get_owned(db, integracao_id, owner)
    await db.delete(o)
    await db.commit()
    return None


@router.put("/sistema", response_model=IntegracaoResponse, tags=["integracoes"])
async def put_sistema(
    body: IntegracaoCreate,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Cria/atualiza a integracao GLOBAL (sistema/oficina). Apenas admin."""
    if not payload.get("superuser"):
        raise HTTPException(status_code=403, detail="Apenas admin pode definir a integracao do sistema")
    owner = _owner_id(payload)
    res = await db.execute(select(IntegracaoIA).where(IntegracaoIA.is_global.is_(True)).limit(1))
    o = res.scalar_one_or_none()
    if o is None:
        o = IntegracaoIA(owner_id=owner, is_global=True)
        db.add(o)
    o.provider = body.provider
    o.api_key_enc = encrypt(body.api_key)
    o.model = body.model
    o.base_url = body.base_url
    o.is_global = True
    o.is_active = True
    o.aceite_termos = True
    o.aceite_em = datetime.now(timezone.utc)
    o.aceite_por = owner
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Nao foi possivel salvar a integracao do sistema")
    await db.refresh(o)
    return _resp(o)