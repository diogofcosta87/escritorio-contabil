"""Celery worker para processamento de documentos e agendamentos."""

from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "escritorio_contabil",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)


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
