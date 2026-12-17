# Escritório Contábil - Backend API

Sistema de automação para escritório contábil com IA integrada. Backend em **FastAPI + SQLAlchemy + SQL Server + Celery**.

## 🚀 Quick Start

### Pré-requisitos
- Docker + Docker Compose
- Python 3.11+ (para desenvolvimento local sem Docker)

### Com Docker (Recomendado)

```bash
cd backend

# 1. Copia variáveis de ambiente
cp .env.example .env

# 2. Sobe a stack completa (SQL Server, Redis, ChromaDB, API, Worker, Beat)
docker compose up -d --build

# 3. Roda migrações
docker compose exec api alembic upgrade head

# 4. Cria superusuário inicial
docker compose exec api python -m app.scripts.create_superuser
```

**Serviços disponíveis:**
| Serviço | URL | Credenciais |
|---------|-----|-------------|
| API (Swagger) | http://localhost:8000/docs | - |
| API (ReDoc) | http://localhost:8000/redoc | - |
| Health Check | http://localhost:8000/health | - |
| Flower (Celery) | http://localhost:5555 | admin/admin |
| ChromaDB | http://localhost:8001 | - |

### Desenvolvimento Local (sem Docker)

```bash
cd backend

# 1. Cria venv
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows

# 2. Instala dependências
pip install -e ".[dev]"

# 3. Configura .env (aponta para SQL Server/Redis locais)
cp .env.example .env
# Edite .env com suas credenciais

# 4. Roda migrações
alembic upgrade head

# 5. Inicia API
uvicorn app.main:app --reload

# 6. Em outro terminal: inicia worker
celery -A app.workers.document_processor.celery_app worker --loglevel=info

# 7. Em outro terminal: inicia beat (agendador)
celery -A app.workers.document_processor.celery_app beat --loglevel=info
```

## 📁 Estrutura do Projeto

```
backend/
├── app/
│   ├── api/
│   │   ├── deps.py           # Dependências (auth, DB, permissões)
│   │   └── v1/
│   │       ├── auth.py       # Login, register, tokens
│   │       ├── clientes.py   # CRUD clientes
│   │       ├── obrigacoes.py # Calendário de obrigações
│   │       └── documentos.py # Upload + processamento IA
│   ├── core/
│   │   ├── config.py         # Settings (Pydantic Settings)
│   │   └── security.py       # Hash senha, tokens
│   ├── db/
│   │   ├── base.py           # Modelos base (UUID, timestamps, soft delete)
│   │   └── session.py        # Engine async, session factory
│   ├── models/
│   │   ├── __init__.py       # Cliente, Obrigacao, Documento, Contrato
│   │   └── usuario.py        # Usuario, perfis, permissões
│   ├── schemas/
│   │   └── __init__.py       # Pydantic models (request/response)
│   ├── services/
│   │   └── document_ia.py    # Pipeline IA (OCR, extração, embeddings)
│   ├── workers/
│   │   └── document_processor.py  # Celery tasks
│   └── main.py               # FastAPI app
├── alembic/                  # Migrações
│   ├── env.py
│   └── versions/
│       └── 0001_initial.py
├── tests/
├── uploads/                  # Arquivos uploadados (gitignored)
├── .env.example
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
└── README.md
```

## 🔐 Autenticação & Autorização

### Perfis de Usuário
| Perfil | Acesso |
|--------|--------|
| `ADMIN` | Total (todos clientes, todos setores) |
| `GESTAO` | Total (todos clientes, todos setores) |
| `FINANCEIRO` | Seus clientes + setor Financeiro |
| `FISCAL` | Seus clientes + setor Fiscal |
| `CONTABIL` | Seus clientes + setor Contábil |
| `DP` | Seus clientes + setor DP |
| `ATENDIMENTO` | Seus clientes + setor Atendimento |

### Fluxo de Login
```bash
# 1. Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123"

# Response: { "access_token": "...", "token_type": "bearer" }

# 2. Usa access token
curl -H "Authorization: Bearer <access_token>" http://localhost:8000/api/v1/clientes

```

## 📚 Endpoints Principais

### Clientes
```
POST   /api/v1/clientes              # Criar cliente
GET    /api/v1/clientes              # Listar (paginado, filtros)
GET    /api/v1/clientes/{id}         # Obter cliente
PATCH  /api/v1/clientes/{id}         # Atualizar
DELETE /api/v1/clientes/{id}         # Soft delete
POST   /api/v1/clientes/importar     # Import CSV/Excel (base64)
```

### Obrigações
```
POST   /api/v1/obrigacoes                    # Criar obrigação
GET    /api/v1/obrigacoes                    # Listar (filtros avançados)
GET    /api/v1/obrigacoes/dashboard/resumo   # Resumo por setor
GET    /api/v1/obrigacoes/vencendo           # Vencendo nos próximos N dias
GET    /api/v1/obrigacoes/{id}               # Obter
PATCH  /api/v1/obrigacoes/{id}               # Atualizar
POST   /api/v1/obrigacoes/{id}/concluir      # Marcar concluída
DELETE /api/v1/obrigacoes/{id}               # Cancelar
```

### Documentos
```
POST   /api/v1/documentos/upload     # Upload + enfileira processamento IA
GET    /api/v1/documentos            # Listar
GET    /api/v1/documentos/{id}       # Obter (com dados extraídos)
GET    /api/v1/documentos/{id}/download  # Download arquivo
POST   /api/v1/documentos/{id}/reprocessar  # Reprocessar IA
DELETE /api/v1/documentos/{id}       # Deletar
```

## 🤖 Processamento de Documentos com IA

### Pipeline Automático
1. **Upload** → Salva arquivo, calcula SHA256, cria registro `status=RECEBIDO`
2. **Celery Task** → `process_document_task` processa assincronamente
3. **Extração** → Por tipo MIME:
   - PDF: `pymupdf` → `pdfplumber` → OCR (fallback)
   - Imagens: `PaddleOCR`
   - Office: `markitdown`
   - CSV/XML/Texto: Parsers nativos
4. **Estruturação** → Regex patterns + regras por tipo (NF-e, boleto, contrato, certidão)
5. **Embeddings** → `sentence-transformers` → ChromaDB (TODO)
6. **Atualiza BD** → `status=PROCESSADO`, `dados_extraidos`, `confianca_ia`

### Tipos Suportados
| Tipo | Extensões | Método |
|------|-----------|--------|
| PDF (texto) | .pdf | pymupdf + pdfplumber |
| PDF (imagem) | .pdf | OCR (PaddleOCR) |
| Imagens | .png, .jpg, .jpeg | OCR |
| Word | .docx | markitdown |
| Excel | .xlsx | markitdown |
| PowerPoint | .pptx | markitdown |
| CSV | .csv | csv.DictReader |
| XML | .xml | ElementTree |
| Texto | .txt | Leitura direta |

### Extração Estruturada (Exemplos)
```json
// NF-e
{
  "cnpj": "12.345.678/0001-90",
  "emitente": "EMPRESA EXEMPLO LTDA",
  "destinatario": "CLIENTE EXEMPLO",
  "valor_total": "1.234,56",
  "data_emissao": "15/01/2024",
  "chave_nfe": "12345678901234567890123456789012345678901234"
}

// Boleto
{
  "linha_digitavel": "12345.67890 12345.678901 12345.678901 1 12345678901234",
  "codigo_barras": "12345678901234567890123456789012345678901234",
  "vencimento": "20/01/2024",
  "valor": "500,00"
}
```

## 🗄️ Banco de Dados

### Migrações (Alembic)
```bash
# Criar nova migração
alembic revision --autogenerate -m "descrição"

# Aplicar migrações
alembic upgrade head

# Reverter última
alembic downgrade -1

# Ver histórico
alembic history
```

### Tabelas Principais
- `usuarios` - Usuários do sistema
- `clientes` - Cadastro único de clientes
- `usuario_clientes` - M:N usuários ↔ clientes (LGPD)
- `contratos` - Contratos de honorários
- `obrigacoes` - Calendário único de obrigações
- `documentos` - Documentos capturados + dados IA

## 💰 Gerar honorários mensais

Gera uma cobrança (`Honorarios AAAA-MM`, status `PENDENTE`) por cliente com
`valor_honorario_mensal` e `vencimento_honorario_dia`, para o mês informado.
Idempotente: não duplica se já existir. Ajusta o dia para o fim do mês quando
necessário (ex.: dia 31 em fevereiro).

```bash
# só conta, não grava
python -m app.scripts.gerar_honorarios --ano 2026 --mes 12 --dry-run
# grava
python -m app.scripts.gerar_honorarios --ano 2026 --mes 12
```

> Agendamento automático (Celery Beat) fica como próximo passo; por rode o
> comando mensalmente (ou via script/agendador).

## ⚙️ Tasks Agendadas (Celery Beat)

| Task | Frequência | Função |
|------|------------|--------|
| `generate_obrigacoes_recorrentes_task` | Diária | Gera honorários mensais, SPEDs, etc. |
| `check_vencimentos_task` | Horária | Alertas 1/3/5/7 dias, marca EM_ATRASO |

## 🧪 Testes

```bash
# Roda todos os testes
pytest

# Com coverage
pytest --cov=app --cov-report=html

# Apenas unitários
pytest tests/unit

# Apenas integração
pytest tests/integration
```

## 📦 Deploy Produção

### Variáveis Críticas
```bash
# .env produção
DEBUG=false
SECRET_KEY=<chave-forte-32-chars+>
DB_PASSWORD=<senha-forte-sql-server>
REDIS_PASSWORD=<senha-redis>
OCR_USE_GPU=true  # Se tiver GPU
EMBEDDING_DEVICE=cuda
```

### Docker Compose Produção
```yaml
# docker-compose.prod.yml
services:
  api:
    build:
      target: production
    environment:
      - DEBUG=false
    deploy:
      replicas: 3
      resources:
        limits:
          memory: 1G
  worker:
    deploy:
      replicas: 2
```

## 🛠️ Scripts Úteis

```bash
# Cria superusuário
python -m app.scripts.create_superuser

# Popula dados de teste
python -m scripts.seed_data

# Verifica saúde dos serviços
curl http://localhost:8000/health
curl http://localhost:8001/api/v1/heartbeat  # ChromaDB
redis-cli ping  # Redis
```

## 📄 Licença

Proprietário - Projeto piloto interno.