# Nota 2 — Ambiente: testes/demonstrações (Windows) vs produção (Linux)

- Este ambiente (Windows 11) é usado SOMENTE para testes e demonstrações.
  Não tratar como produção. A produção será em um servidor Linux.
- Logo, validar sempre em Docker/Linux antes de ir para produção.

## Estado do ambiente
- Python do sistema: 3.14.9 (sem sqlalchemy/pydantic_settings instalados).
- O `.venv` do backend é layout Linux (`bin/`), não roda no Windows — usar Docker ou um venv Windows.
- SQL Server roda em Docker (container `escritorio-sqlserver`, porta 1433).

## Cuidados para produção (Linux)
- Caminhos com Windows no código (ex.: `DOCUMENTS_DIR` default `C:\Projetos\documentos`)
  precisam virar config por variável de ambiente no deploy (o .env/compose define por ambiente).
- Segredos fora do git (`.env` ignorado); `SECRET_KEY` obrigatório (falha ao subir se fraca).
- Migrations: `alembic upgrade head`; tarefas agendadas via worker/Celery (Beat).

## Como validar antes de produção
- `docker compose up -d api` (ou a stack)
- `docker compose exec api alembic upgrade head`
- smoke test de endpoints (health, login, rascunhos)
