"""Documentos: upload, extracao de texto e (opcional) validacao com IA.

Storage local: DOCUMENTS_DIR (default C:\Projetos\documentos).
Se 'usar_ia' = true, exige integracao de IA ativa do usuario; caso contrario,
apenas extrai o texto (sem IA).
"""

import json
import os
import uuid
from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_superuser, get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.cliente import Cliente
from app.models.documento import Documento
from app.models.integracao_ia import IntegracaoIA
from app.schemas.documento import DocumentoResponse
from app.services.extract import extract_text
from app.services.fields import extract_fields
from app.services.ia_extract import extract_with_ia
from app.services.log import log_evento

router = APIRouter()

DOCS_DIR = os.environ.get("DOCUMENTS_DIR", r"C:\Projetos\documentos")
os.makedirs(DOCS_DIR, exist_ok=True)

ALLOWED_EXT = {".pdf", ".png", ".jpg", ".jpeg", ".txt", ".docx", ".xlsx"}
MAX_UPLOAD_BYTES = settings.max_upload_mb * 1024 * 1024


async def _get(db: AsyncSession, doc_id: UUID) -> Documento:
    res = await db.execute(select(Documento).where(Documento.id == doc_id, Documento.deleted_at.is_(None)))
    d = res.scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Documento nao encontrado")
    return d


async def _nome_cliente(db: AsyncSession, cliente_id: UUID) -> str | None:
    res = await db.execute(select(Cliente.razao_social).where(Cliente.id == cliente_id))
    return res.scalar_one_or_none()


def _resp(d: Documento, nome: str | None, with_text: bool) -> DocumentoResponse:
    return DocumentoResponse(
        id=d.id, cliente_id=d.cliente_id, cliente_nome=nome, tipo=d.tipo,
        arquivo_original=d.arquivo_original, mime=d.mime, tamanho=d.tamanho or 0,
        status=d.status, ia_status=d.ia_status, ia_erro=d.ia_erro,
        texto_extraido=(d.texto_extraido if with_text else None),
        dados_estruturados=(d.dados_estruturados if with_text else None),
        campos=(d.campos if with_text else None),
        criado_em=d.created_at,
    )


async def _processar(db: AsyncSession, d: Documento, integracao: IntegracaoIA | None):
    path = os.path.join(DOCS_DIR, d.arquivo_path)
    texto = ""
    try:
        texto = extract_text(path, d.arquivo_original) or ""
    except Exception:
        texto = ""
    d.texto_extraido = texto or None
    d.campos = json.dumps(extract_fields(texto or None, d.tipo), ensure_ascii=False) if (texto or "").strip() else None
    if integracao is not None:
        if not texto:
            d.ia_status = "ERRO"
            d.ia_erro = "Sem texto extraido para validacao"
        else:
            dados, err = extract_with_ia(integracao, texto)
            if err:
                d.ia_status = "ERRO"
                d.ia_erro = err[:1000]
            else:
                d.ia_status = "OK"
                d.ia_erro = None
                d.dados_estruturados = json.dumps(dados, ensure_ascii=False)
    else:
        d.ia_status = "NAO_USADO"
        d.ia_erro = None
    d.status = "PROCESSADO" if (texto or d.dados_estruturados) else "ERRO"
    d.updated_at = datetime.now(timezone.utc)


@router.get("", response_model=list[DocumentoResponse], tags=["documentos"])
async def list_documentos(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    cliente_id: UUID | None = None,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
):
    q = select(Documento).where(Documento.deleted_at.is_(None))
    if cliente_id:
        q = q.where(Documento.cliente_id == cliente_id)
    if status:
        q = q.where(Documento.status == status)
    q = q.order_by(Documento.created_at.desc()).limit(limit).offset(offset)
    rows = (await db.execute(q)).scalars().all()
    cids = [r.cliente_id for r in rows]
    names = {}
    if cids:
        res = await db.execute(select(Cliente.id, Cliente.razao_social).where(Cliente.id.in_(cids)))
        names = {row.id: row.razao_social for row in res.all()}
    return [_resp(d, names.get(d.cliente_id), False) for d in rows]


@router.post("", response_model=DocumentoResponse, status_code=status.HTTP_201_CREATED, tags=["documentos"])
async def upload_documento(
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
    cliente_id: UUID = Form(...),
    tipo: str = Form("Outro"),
    usar_ia: bool = Form(False),
):
    """Upload, extracao de texto e (opcional) validacao com IA."""
    sub = UUID(payload["sub"])
    res = await db.execute(select(Cliente.id).where(Cliente.id == cliente_id, Cliente.deleted_at.is_(None)))
    if res.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Cliente nao encontrado")
    integracao = None
    if usar_ia:
        try:
            # prefere a integracao GLOBAL (sistema/oficina); senao, a do proprio usuario
            rows = (await db.execute(
                select(IntegracaoIA).where(IntegracaoIA.is_global.is_(True), IntegracaoIA.is_active == True)
                .order_by(IntegracaoIA.created_at.desc())
            )).scalars().all()
            if not rows:
                rows = (await db.execute(
                    select(IntegracaoIA).where(IntegracaoIA.owner_id == sub, IntegracaoIA.is_active == True)
                    .order_by(IntegracaoIA.created_at.desc())
                )).scalars().all()
            integracao = rows[0] if rows else None
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Erro ao consultar integracao: {e}")
        if not integracao:
            raise HTTPException(status_code=400, detail="Nenhuma integracao de IA ativa (sistema ou usuario). Cadastre/ative na aba Integracao ou desmarque a opcao.")
    ext = os.path.splitext(file.filename or "")[1].lower() or ".bin"
    if ext not in ALLOWED_EXT:
        raise HTTPException(status_code=415, detail="Tipo de arquivo nao permitido")
    stored = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(DOCS_DIR, stored)
    size = 0
    try:
        with open(dest, "wb") as f:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="Arquivo maior que o limite permitido")
                f.write(chunk)
    except HTTPException:
        if os.path.exists(dest):
            os.remove(dest)
        raise
    d = Documento(
        cliente_id=cliente_id, tipo=tipo, arquivo_original=file.filename or stored,
        arquivo_path=stored, mime=file.content_type, tamanho=size,
        status="RECEBIDO", ia_status=("PENDENTE" if usar_ia else "NAO_USADO"),
        integracao_id=integracao.id if integracao else None, created_by=sub,
    )
    db.add(d)
    await db.commit()
    await db.refresh(d)
    await _processar(db, d, integracao)
    await db.commit()
    await log_evento(
        db, tipo="documento", entidade="documento", entidade_id=d.id,
        acao="CRIAR", detalhe=f"{d.arquivo_original} status={d.status} ia={d.ia_status}",
        usuario_id=sub,
    )
    await db.commit()
    nome = await _nome_cliente(db, cliente_id)
    return _resp(d, nome, True)


@router.get("/{doc_id}", response_model=DocumentoResponse, tags=["documentos"])
async def get_documento(
    doc_id: UUID,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    d = await _get(db, doc_id)
    return _resp(d, await _nome_cliente(db, d.cliente_id), True)


@router.patch("/{doc_id}/retry", response_model=DocumentoResponse, tags=["documentos"])
async def retry_documento(
    doc_id: UUID,
    payload: Annotated[dict, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    d = await _get(db, doc_id)
    integracao = None
    if d.integracao_id:
        res = await db.execute(select(IntegracaoIA).where(IntegracaoIA.id == d.integracao_id, IntegracaoIA.is_active== True))
        integracao = res.scalars().first()
    await _processar(db, d, integracao)
    await db.commit()
    await log_evento(db, tipo="documento", entidade="documento", entidade_id=d.id, acao="REPROCESSAR",
                    detalhe=f"status={d.status} ia={d.ia_status}", usuario_id=UUID(payload["sub"]))
    await db.commit()
    return _resp(d, await _nome_cliente(db, d.cliente_id), True)


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["documentos"])
async def delete_documento(
    doc_id: UUID,
    payload: Annotated[dict, Depends(get_current_superuser)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    d = await _get(db, doc_id)
    d.deleted_at = datetime.now(timezone.utc)
    await log_evento(db, tipo="documento", entidade="documento", entidade_id=d.id, acao="EXCLUIR",
                    detalhe=d.arquivo_original, usuario_id=UUID(payload["sub"]))
    await db.commit()
    return None