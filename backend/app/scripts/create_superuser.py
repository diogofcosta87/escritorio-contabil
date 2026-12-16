"""Cria superusuario admin do sistema."""

import asyncio

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models.usuario import Usuario


async def main() -> None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Usuario).where(Usuario.username == "admin"))
        if result.scalar_one_or_none():
            print("Usuario admin ja existe.")
            return
        admin = Usuario(
            username="admin",
            email="admin@escritorio.contabil",
            hashed_password=hash_password("admin123"),
            nome_completo="Administrador",
            perfil="ADMIN",
            superuser=True,
            ativo=True,
        )
        session.add(admin)
        await session.commit()
        print("Superusuario admin criado (admin / admin123)")


if __name__ == "__main__":
    asyncio.run(main())
