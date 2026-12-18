# Deploy / Produção (Linux)

> Este ambiente (Windows) é teste/demonstração. Produção é em servidor Linux.

## Pré-requisitos (Linux)
- Docker + Docker Compose (v2).
- Porta 8000 (API) e 5555 (Flower, restrito).
- Diretório de documentos persistente (ex.: /var/escritorio/documentos).

## Secrets (.env — FORA do git, permissão 600)
- `SECRET_KEY` forte (>=32 chars) — o app falha ao subir se ausente/fraca (fail-fast).
- `SQL_SA_PASSWORD` (senha do sa do SQL Server) — passa ao container via env (não hardcode).
- `DOCUMENTS_DIR` (caminho no servidor; volume/mapeado).
- `DB_PASSWORD` (usuário app), `CELERY_*`, etc. (ver `backend/.env.example`).
- Não versionar `.env`; usar secret manager/segredo do host.

## Subir (produção)
```bash
cd backend
docker compose build api worker beat flower
docker compose up -d
docker compose exec api alembic upgrade head
docker compose exec api python -m app.scripts.create_superuser   # se ainda nao existir
# seed opcional (demo): docker compose exec api python -m app.scripts.seed_data
```
- Flower: restritar acesso (bind/afinidade/auth) — não expor publicamente.
- API atrás de reverse proxy (nginx/caddy) com HTTPS.

## Hardening (já no código / confirmar)
- `SECRET_KEY` forte obrigatório (fail-fast se ausente/fraca).
- Cadastro público desligado; deletes/edits só superusuário.
- Rascunhos: nunca auto-envio (PENDENTE_APROVACAO/enviado=false); efeito legal/fiscal exige aprovacao humana.
- Sem credenciais em código/git; senhas via env/secret.
- SQL Server: firewall/aceite só a rede do app; backups regulares (`mysqldump`/`sqlcmd` + uploads).

## Migrações
- `alembic upgrade head` (idempotentes; 0009-0012 incluídos).
- Backup antes de migração em produção.

## Watchdog / agendamentos
- Beat (08:00 cobrancas, 09:00 agentes, 10:00 atendimento) + worker processando.
- Monitorar Flower + logs; alertar falha de tarefas.

## Validação pós-deploy (smoke)
- `/health`, login, `GET /api/v1/rascunhos?status=PENDENTE_APROVACAO`.
- Subir um documento (upload) → PROCESSADO + texto → Atendimento gera rascunho de resposta.
- Rodar tarefas na hora (`criar_rascunhos_regra/agentes/atendimento`) e conferir rascunhos (sem auto-send, idempotente).

## Produção: override + proxy + backup
- Override prod: `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d`
  (restart policies, DEBUG=false, Flower não exposto publicamente).
- Proxy HTTPS: copiar `deploy/Caddyfile` para `/etc/caddy/Caddyfile` (domínio + IP do serviço `api`);
  Caddy faz TLS automático. Flower só via SSH/VPN (não publicar).
- Backup automático: `backend/scripts/backup.sh` (dump SQL + tar uploads, retenção 14 dias);
  agendar via cron/systemd timer (ex.: diário 03:00). Testar restore antes de ir a produção.