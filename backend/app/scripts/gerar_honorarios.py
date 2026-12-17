"""CLI para gerar cobrancas de honorarios de um mes.

Uso:
    python -m app.scripts.gerar_honorarios --ano 2026 --mes 12
    python -m app.scripts.gerar_honorarios --ano 2026 --mes 12 --dry-run
"""

import argparse
import asyncio
from datetime import date

from app.services.honorarios import gerar_honorarios


async def run(ano: int, mes: int, dry_run: bool) -> None:
    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        res = await gerar_honorarios(session, ano, mes, dry_run=dry_run)
        print(res)


def main() -> None:
    p = argparse.ArgumentParser(description="Gera cobrancas de honorarios de um mes")
    p.add_argument("--ano", type=int, default=date.today().year)
    p.add_argument("--mes", type=int, default=date.today().month)
    p.add_argument("--dry-run", action="store_true", help="so conta, nao grava")
    a = p.parse_args()
    asyncio.run(run(a.ano, a.mes, a.dry_run))


if __name__ == "__main__":
    main()
