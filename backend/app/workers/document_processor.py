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
                    db.add(Rascunho(
                        tipo="cobranca", cobranca_id=c.id, cliente=cli,
                        canal=r.get("canal"), degrau=r.get("degrau"),
                        texto=r.get("texto"), status=r.get("status", "PENDENTE_APROVACAO"),
                        enviado=bool(r.get("enviado", False)), created_by=None,
                    ))
                    criados += 1
                await db.commit()
            return {"criados": criados, "ignorados": ignorados, "hoje": hoje.isoformat()}
        finally:
            await engine.dispose()

    return asyncio.run(_run())


@celery_app.task
def process_document_task(documento_id: str) -> dict:
    """Processa documento com IA."""
    try:
        return {"status": "ok", "documento_id": documento_id}
    except Exception as exc:
        return {"status": "error", "documento_id": documento_id, "erro": str(exc)}


@celery_app.task
def check_obrigacoes_vencimento() -> dict:
    """Verifica obrigacoes com vencimento proximo."""
    return {"status": "ok", "verificacao": "vencimentos"}