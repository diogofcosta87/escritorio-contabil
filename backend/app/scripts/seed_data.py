"""Seed de dados de teste para demonstracao."""

import asyncio

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models.usuario import Usuario


USUARIOS_SEED = [
    {"username": "admin", "password": "admin123", "nome": "Administrador", "perfil": "ADMIN", "superuser": True},
    {"username": "financeiro", "password": "financeiro123", "nome": "Financeiro", "perfil": "FINANCEIRO", "superuser": False},
    {"username": "fiscal", "password": "fiscal123", "nome": "Fiscal", "perfil": "FISCAL", "superuser": False},
    {"username": "contabil", "password": "contabil123", "nome": "Contabil", "perfil": "CONTABIL", "superuser": False},
    {"username": "dp", "password": "dp123", "nome": "DP", "perfil": "DP", "superuser": False},
    {"username": "atendimento", "password": "atendimento123", "nome": "Atendimento", "perfil": "ATENDIMENTO", "superuser": False},
]


async def main() -> None:
    async with AsyncSessionLocal() as session:
        for u in USUARIOS_SEED:
            result = await session.execute(select(Usuario).where(Usuario.username == u["username"]))
            if result.scalar_one_or_none():
                print(f"Usuario {u['username']} ja existe.")
                continue
            session.add(Usuario(
                username=u["username"],
                email=f"{u['username']}@escritorio.contabil",
                hashed_password=hash_password(u["password"]),
                nome_completo=u["nome"],
                perfil=u["perfil"],
                superuser=u["superuser"],
                ativo=True,
            ))
        await session.commit()
        print(f"Seed concluido: {len(USUARIOS_SEED)} usuarios criados.")


if __name__ == "__main__":
    asyncio.run(main())
