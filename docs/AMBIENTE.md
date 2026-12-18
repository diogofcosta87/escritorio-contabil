# Nota 2 — Ambiente: testes/demonstrações (Windows) vs produção (Linux)

- Este ambiente (Windows 11) é usado SOMENTE para testes e demonstrações.
  Não tratar como produção. A produção será em um servidor Linux.
- Valide sempre em Docker/Linux antes de ir para produção.

## Stack (Docker Compose) — tudo no Windows via Docker Desktop
- `backend/docker-compose.yml`: sqlserver, redis, chroma, api, worker, beat, flower.
- Rodar: `docker compose up -d` (api/worker/beat/flower sobem junto).
- Migrações/superusuario/seed dentro do container api:
  - `docker compose exec api alembic upgrade head`
  - `docker compose exec api python -m app.scripts.create_superuser`
  - `docker compose exec api python -m app.scripts.seed_data`
- Setup one-shot (PowerShell): `backend/setup-windows.ps1` (build + up + migrações + seed).
- Monitor: Flower http://localhost:5555/flower (admin/admin).

## Agendamentos (Beat) e rascunhos
- `app/workers/document_processor.py`: tarefa `criar_rascunhos_regra` cria rascunhos
  de cobrança a partir da régua (janela D+10 atrasado a D-30), SEM enviar
  (sempre PENDENTE_APROVACAO / enviado=False) e sem duplicar.
- Beat agenda `criar_rascunhos_diario` diário 08:00 (`beat_schedule`).
- Rodar a tarefa na hora: `docker compose exec worker python -c "from app.workers.document_processor import criar_rascunhos_regra; print(criar_rascunhos_regra())"`.
- Aprovar/recusar no painel (Rascunhos) — aprovado vira cobrança real; recusado sem efeito.
  Nada envia sozinho (enviado=false).

## Caminhos / documentos (por ambiente)
- `DOCUMENTS_DIR` é configurável (default no código: `C:\Projetos\documentos`).
- No container Docker: `DOCUMENTS_DIR=/app/uploads` (volume `./uploads:/app/uploads`) — já no compose.
- Linux/produção: ajuste `DOCUMENTS_DIR` para o caminho do servidor no .env/compose.

## Segredos / produção (Linux)
- `.env` fora do git; `SECRET_KEY` forte obrigatório (falha ao subir se fraca).
- `SQL_SA_PASSWORD` no compose via `${SQL_SA_PASSWORD}` (não hardcoded).
- Migrations: `alembic upgrade head`; tarefas via worker/Celery (Beat).

## Como validar antes de produção
- `docker compose build api worker beat && docker compose up -d`
- `docker compose exec api alembic upgrade head`
- smoke: `/health`, login, `GET /api/v1/rascunhos?status=PENDENTE_APROVACAO`,
  rodar `criar_rascunhos_regra` e conferir rascunhos (PENDENTE_APROVACAO/enviado=false).