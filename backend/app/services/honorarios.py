"""Geracao mensal de honorarios a partir do cadastro de clientes.

Cria uma Cobranca (status PENDENTE) por cliente ativo com valor_honorario_mensal
e vencimento_honorario_dia, para o mes informado. Idempotente: nao duplica se ja
existir cobranca com a mesma descricao (mes) para o cliente.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cliente import Cliente
from app.models.cobranca import Cobranca
from app.services.dates import vencimento_do_mes


async def gerar_honorarios(session: AsyncSession, ano: int, mes: int, *, dry_run: bool = False) -> dict:
    res = await session.execute(
        select(Cliente).where(
            Cliente.deleted_at.is_(None),
            Cliente.vencimento_honorario_dia.is_not(None),
        )
    )
    clientes = res.scalars().all()
    criadas = puladas = sem_valor = 0
    for c in clientes:
        if c.valor_honorario_mensal is None:
            sem_valor += 1
            continue
        desc = f"Honorarios {ano:04d}-{mes:02d}"
        existe = await session.execute(
            select(Cobranca.id).where(
                Cobranca.cliente_id == c.id,
                Cobranca.descricao == desc,
                Cobranca.deleted_at.is_(None),
            )
        )
        if existe.scalar_one_or_none():
            puladas += 1
            continue
        if dry_run:
            criadas += 1
            continue
        session.add(
            Cobranca(
                cliente_id=c.id,
                descricao=desc,
                valor=float(c.valor_honorario_mensal),
                data_vencimento=vencimento_do_mes(ano, mes, c.vencimento_honorario_dia),
                status="PENDENTE",
            )
        )
        criadas += 1
    if not dry_run:
        await session.commit()
    return {"mes": f"{ano:04d}-{mes:02d}", "criadas": criadas, "puladas": puladas, "sem_valor": sem_valor}
