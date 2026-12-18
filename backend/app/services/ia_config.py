"""Resolucao da integracao de IA: sistema (oficina) com fallback por usuario."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integracao_ia import IntegracaoIA


async def get_system_integracao(db: AsyncSession):
    """Integracao global (oficina/admin), se existir."""
    res = await db.execute(
        select(IntegracaoIA).where(
            IntegracaoIA.is_global.is_(True), IntegracaoIA.is_active.is_(True)
        ).limit(1)
    )
    return res.scalar_one_or_none()


async def get_ia_integracao(db: AsyncSession, user_id):
    """Usa a global (oficina) se houver; senao, a do proprio usuario."""
    system = await get_system_integracao(db)
    if system is not None:
        return system
    res = await db.execute(
        select(IntegracaoIA).where(
            IntegracaoIA.owner_id == user_id, IntegracaoIA.is_active.is_(True)
        ).limit(1)
    )
    return res.scalar_one_or_none()
