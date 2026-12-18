"""Celery worker para processamento de documentos e agendamentos.

Tarefa de negocio: criar_rascunhos_regra popula a tabela rascunhos a partir da
rega de cobrancas (agente Financeiro), SEM enviar (sempre PENDENTE_APROVACAO,
enviado=False) e sem duplicar. Agendada no Beat (diario).
"""

import asyncio
from datetime import date, timedelta

from celery import Celery
from celery.schedules import crontab
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.agents.financeiro import rascunho_cobranca
from app.core.config import settings
from app.models.cliente import Cliente
from app.models.cobranca import Cobranca
from app.models.rascunho import Rascunho
from app.agents import AGENTES_OBRIGACAO
from app.models.obrigacao import Obrigacao
from app.models.documento import Documento
from app.services.document_ia import extract_document_text, classify_document_type
from app.services.extract import extract_text
from app.services.fields import extract_fields
from app.services.ia_extract import extract_with_ia
from app.models.integracao_ia import IntegracaoIA
import os, json, uuid
from datetime import datetime, timezone
from app.services.ia_text import gerar_texto
from app.services.ia_config import get_system_integracao

# Janela (dias) da regua que gera rascunho: de atraso D+10 a D-30.
JANELA_ATRASO = -10
JANELA_FUTURO = 30

celery_app = Celery(
    "escritorio_contabil",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.beat_schedule = {
    "criar-rascunhos-diario": {
        "task": "app.workers.document_processor.criar_rascunhos_regra",
        "schedule": crontab(hour=8, minute=0),
    },
    "criar-rascunhos-agentes": {
        "task": "app.workers.document_processor.criar_rascunhos_agentes",
        "schedule": crontab(hour=9, minute=0),
    },
    "criar-rascunhos-atendimento": {
        "task": "app.workers.document_processor.criar_rascunhos_atendimento",
        "schedule": crontab(hour=10, minute=0),
    },
}


@celery_app.task
def criar_rascunhos_regra():
    """Cria rascunhos de cobranca para a regua (idempotente).

    Nao envia: cada rascunho nasce PENDENTE_APROVACAO / enviado=False e so
    vira cobranca real apos aprovacao humana. Ja existe rascunho pendente/
    aprovado para a cobranca -> pula (sem duplicar).
    """

    async def _run():
        engine = create_async_engine(settings.database_url)
        Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        criados = 0
        ignorados = 0
        try:
            async with Session() as db:
                ia = await get_system_integracao(db)
                hoje = date.today()
                ini = hoje + timedelta(days=JANELA_ATRASO)
                fim = hoje + timedelta(days=JANELA_FUTURO)
                rows = (await db.execute(select(Cobranca).where(
                    Cobranca.deleted_at.is_(None),
                    Cobranca.status.notin_(["PAGO", "CANCELADO"]),
                    Cobranca.data_vencimento >= ini,
                    Cobranca.data_vencimento <= fim,
                ))).scalars().all()
                for c in rows:
                    dias = (c.data_vencimento - hoje).days
                    existe = (await db.execute(select(Rascunho).where(
                        Rascunho.cobranca_id == c.id,
                        Rascunho.status.in_(["PENDENTE_APROVACAO", "APROVADO"]),
                    ))).scalar_one_or_none()
                    if existe:
                        ignorados += 1
                        continue
                    cli = (await db.execute(
                        select(Cliente.razao_social).where(Cliente.id == c.cliente_id)
                    )).scalar_one_or_none() or "Cliente"
                    r = rascunho_cobranca(
                        cliente=cli, valor=float(c.valor),
                        vencimento=c.data_vencimento.isoformat(), dias=dias,
                    )
                    texto = r.get("texto"); texto_ia = False
                    if ia is not None:
                        _gen = gerar_texto(ia, cliente=cli, valor=float(c.valor),
                            vencimento=c.data_vencimento.isoformat(), degrau=(r.get("degrau") or ""),
                            descricao=c.descricao or "", base_texto=r.get("texto"))
                        if _gen: texto = _gen; texto_ia = True
                    db.add(Rascunho(
                        tipo="cobranca", cobranca_id=c.id, cliente=cli,
                        canal=r.get("canal"), degrau=(r.get("degrau") or ""),
                        texto=texto, status=r.get("status", "PENDENTE_APROVACAO"),
                        enviado=bool(r.get("enviado", False)), texto_ia=texto_ia, created_by=None,
                    ))
                    criados += 1
                await db.commit()
            return {"criados": criados, "ignorados": ignorados, "hoje": hoje.isoformat()}
        finally:
            await engine.dispose()

    return asyncio.run(_run())


JANELA_ATRASO_AG = -10
JANELA_FUTURO_AG = 30


@celery_app.task
def criar_rascunhos_agentes():
    """Cria rascunhos por setor (DP/Fiscal/Contabil/Gestao/Atendimento) a partir
    de obrigacoes pendentes. Sem envio (PENDENTE_APROVACAO/enviado=False) e sem duplicar."""

    async def _run():
        engine = create_async_engine(settings.database_url)
        Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        criados = 0
        ignorados = 0
        try:
            async with Session() as db:
                ia = await get_system_integracao(db)
                hoje = date.today()
                ini = hoje + timedelta(days=JANELA_ATRASO_AG)
                fim = hoje + timedelta(days=JANELA_FUTURO_AG)
                rows = (await db.execute(select(Obrigacao).where(
                    Obrigacao.deleted_at.is_(None),
                    Obrigacao.status == "PENDENTE",
                    Obrigacao.setor_responsavel.in_(list(AGENTES_OBRIGACAO.keys())),
                    Obrigacao.data_vencimento >= ini,
                    Obrigacao.data_vencimento <= fim,
                ))).scalars().all()
                for o in rows:
                    ag = AGENTES_OBRIGACAO.get(o.setor_responsavel)
                    if not ag:
                        continue
                    existe = (await db.execute(select(Rascunho).where(
                        Rascunho.obrigacao_id == o.id,
                        Rascunho.status.in_(["PENDENTE_APROVACAO", "APROVADO"]),
                    ))).scalar_one_or_none()
                    if existe:
                        ignorados += 1
                        continue
                    cli = (await db.execute(
                        select(Cliente.razao_social).where(Cliente.id == o.cliente_id)
                    )).scalar_one_or_none() or "Cliente"
                    dias = (o.data_vencimento - hoje).days
                    r = ag.rascunho_obrigacao(
                        cliente=cli, valor=float(o.valor) if o.valor is not None else 0.0,
                        vencimento=o.data_vencimento.isoformat(), dias=dias, descricao=o.descricao,
                    )
                    texto = r.get("texto"); texto_ia = False
                    if ia is not None:
                        _gen = gerar_texto(ia, cliente=cli, valor=float(o.valor) if o.valor is not None else 0.0,
                            vencimento=o.data_vencimento.isoformat(), degrau=(r.get("degrau") or ""),
                            descricao=o.descricao, base_texto=r.get("texto"))
                        if _gen: texto = _gen; texto_ia = True
                    db.add(Rascunho(
                        tipo=f"obrigacao_{o.setor_responsavel.lower()}", obrigacao_id=o.id,
                        cobranca_id=None, cliente=cli, canal=r.get("canal"), degrau=(r.get("degrau") or ""),
                        texto=texto, status=r.get("status", "PENDENTE_APROVACAO"),
                        enviado=bool(r.get("enviado", False)), texto_ia=texto_ia, created_by=None,
                    ))
                    criados += 1
                await db.commit()
            return {"criados": criados, "ignorados": ignorados, "hoje": hoje.isoformat()}
        finally:
            await engine.dispose()

    return asyncio.run(_run())


@celery_app.task
def criar_rascunhos_atendimento():
    """Atendimento via documentos: para cada documento recebido/pendente sem
    rascunho, cria rascunho de resposta ao cliente (IA le/classifica, fallback
    template). Sem envio (PENDENTE_APROVACAO/enviado=False) e sem duplicar."""

    async def _run():
        engine = create_async_engine(settings.database_url)
        Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        criados = 0
        ignorados = 0
        try:
            async with Session() as db:
                ia = await get_system_integracao(db)
                rows = (await db.execute(select(Documento).where(
                    Documento.deleted_at.is_(None),
                    Documento.status.in_(["RECEBIDO", "PENDENTE", "PROCESSADO"]),
                ))).scalars().all()
                for d in rows:
                    existe = (await db.execute(select(Rascunho).where(
                        Rascunho.documento_id == d.id,
                        Rascunho.status.in_(["PENDENTE_APROVACAO", "APROVADO"]),
                    ))).scalar_one_or_none()
                    if existe:
                        ignorados += 1
                        continue
                    cli = (await db.execute(
                        select(Cliente.razao_social).where(Cliente.id == d.cliente_id)
                    )).scalar_one_or_none() or "Cliente"
                    texto_doc = d.texto_extraido or ""
                    if not texto_doc:
                        try:
                            texto_doc = extract_document_text(d.arquivo_path) or ""
                        except Exception:
                            texto_doc = ""
                    tipo_doc = classify_document_type(texto_doc) if texto_doc else "OUTRO"
                    base = (f"Olá {cli}, recebemos seu documento ({tipo_doc}). "
                            "Já estamos analisando e retornaremos com o andamento. "
                            "Se já enviou por outro canal, desconsidere esta mensagem.")
                    texto = base; texto_ia = False
                    if ia is not None:
                        _gen = gerar_texto(ia, cliente=cli, valor=0.0, vencimento="—",
                            degrau="Novo documento", descricao=f"Documento {tipo_doc}",
                            base_texto=base)
                        if _gen: texto = _gen; texto_ia = True
                    db.add(Rascunho(
                        tipo="atendimento_documento", documento_id=d.id, cobranca_id=None,
                        obrigacao_id=None, cliente=cli, canal="whatsapp/email",
                        degrau="Novo documento", texto=texto,
                        status="PENDENTE_APROVACAO", enviado=False, texto_ia=texto_ia,
                        created_by=None,
                    ))
                    criados += 1
                await db.commit()
            return {"criados": criados, "ignorados": ignorados}
        finally:
            await engine.dispose()

    return asyncio.run(_run())


@celery_app.task
def process_document_task(documento_id: str) -> dict:
    """Processa documento: extrai texto, classifica e (se houver IA) valida.
    Atualiza o documento (texto_extraido/dados_estruturados/campos/ia_status/status)."""

    async def _run():
        engine = create_async_engine(settings.database_url)
        Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        try:
            async with Session() as db:
                d = (await db.execute(select(Documento).where(
                    Documento.id == uuid.UUID(documento_id), Documento.deleted_at.is_(None)
                ))).scalar_one_or_none()
                if not d:
                    return {"status": "error", "documento_id": documento_id, "erro": "nao encontrado"}
                integracao = None
                if d.integracao_id:
                    integracao = (await db.execute(select(IntegracaoIA).where(
                        IntegracaoIA.id == d.integracao_id, IntegracaoIA.is_active == True
                    ))).scalar_one_or_none()
                docs_dir = os.environ.get("DOCUMENTS_DIR", r"C:\Projetos\documentos")
                path = os.path.join(docs_dir, d.arquivo_path)
                texto = ""
                try:
                    texto = extract_text(path, d.arquivo_original) or ""
                except Exception:
                    texto = ""
                d.texto_extraido = texto or None
                d.campos = json.dumps(extract_fields(texto, d.tipo), ensure_ascii=False) if (texto or "").strip() else None
                if integracao is not None:
                    if not texto:
                        d.ia_status = "ERRO"; d.ia_erro = "Sem texto extraido para validacao"
                    else:
                        dados, err = extract_with_ia(integracao, texto)
                        if err:
                            d.ia_status = "ERRO"; d.ia_erro = err[:1000]
                        else:
                            d.ia_status = "OK"; d.ia_erro = None
                            d.dados_estruturados = json.dumps(dados, ensure_ascii=False)
                else:
                    d.ia_status = "NAO_USADO"; d.ia_erro = None
                d.status = "PROCESSADO" if (texto or d.dados_estruturados) else "ERRO"
                d.updated_at = datetime.now(timezone.utc)
                await db.commit()
                return {"status": d.status, "documento_id": documento_id, "ia_status": d.ia_status}
        finally:
            await engine.dispose()

    return asyncio.run(_run())


@celery_app.task
def check_obrigacoes_vencimento() -> dict:
    """Verifica obrigacoes com vencimento proximo."""
    return {"status": "ok", "verificacao": "vencimentos"}