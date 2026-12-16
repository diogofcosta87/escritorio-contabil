"""Helper de log de eventos (audit)."""

from app.models.evento import Evento


async def log_evento(db, *, tipo: str, entidade: str, entidade_id, acao: str, detalhe: str | None = None, usuario_id=None):
    db.add(
        Evento(
            tipo=tipo,
            entidade=entidade,
            entidade_id=str(entidade_id) if entidade_id is not None else None,
            acao=acao,
            detalhe=detalhe,
            usuario_id=usuario_id,
        )
    )