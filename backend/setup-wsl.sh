#!/usr/bin/env bash
# ==========================================
# Setup WSL Ubuntu para Escritório Contábil API
# Rode no terminal do WSL Ubuntu (não PowerShell)
# ==========================================

set -euo pipefail

# Usa o diretório atual do script (funciona de qualquer lugar)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$SCRIPT_DIR"
VENV_DIR="$PROJECT_DIR/.venv"

# Cores
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log() { echo -e "${GREEN}[SETUP]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
err() { echo -e "${RED}[ERR]${NC} $*"; }

# Verifica se está no WSL
if ! grep -qi microsoft /proc/version 2>/dev/null; then
    err "Este script deve rodar no WSL Ubuntu, não no PowerShell/Git Bash"
    exit 1
fi

cd "$PROJECT_DIR"
log "Diretório do projeto: $PROJECT_DIR"

# -------------------------------------------------------------------
# 1. Atualiza sistema e instala dependências nativas
# -------------------------------------------------------------------
log "Instalando dependências do sistema (sudo necessário)..."

sudo apt-get update -qq
sudo apt-get install -y -qq \
    curl gnupg2 apt-transport-https unixodbc-dev \
    libgl1 libglib2.0-0 libsm6 libxext6 libxrender-dev libgomp1 \
    build-essential python3-venv python3-pip \
    2>/dev/null | tail -5

# ODBC Driver 18 for SQL Server (Microsoft repo)
log "Configurando repositório Microsoft ODBC..."
curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | \
    sudo gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg 2>/dev/null

echo "deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft-prod.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" | \
    sudo tee /etc/apt/sources.list.d/mssql-release.list >/dev/null

sudo apt-get update -qq
log "Instalando msodbcsql18 (ACEITE EULA quando solicitado)..."
sudo ACCEPT_EULA=Y apt-get install -y msodbcsql18 2>&1 | tail -3

# -------------------------------------------------------------------
# 2. Python venv + dependências
# -------------------------------------------------------------------
log "Criando virtualenv em $VENV_DIR..."
python3 -m venv "$VENV_DIR"
source "$VENV_DIR/bin/activate"

log "Atualizando pip e instalando dependências Python..."
pip install --upgrade pip setuptools wheel -q
pip install -e ".[dev]" -q

# -------------------------------------------------------------------
# 3. Configura .env (detecta IP do host Windows automaticamente)
# -------------------------------------------------------------------
log "Configurando .env..."

# Detecta IP do Windows host (gateway WSL2)
HOST_IP=$(ip route | awk '/default/ {print $3; exit}')
if [[ -z "$HOST_IP" ]]; then
    HOST_IP="172.17.0.1"  # fallback Docker bridge
    warn "Não detectou gateway WSL, usando fallback: $HOST_IP"
else
    log "IP do Windows host detectado: $HOST_IP"
fi

if [[ ! -f .env ]]; then
    cp .env.example .env
    log "Arquivo .env criado a partir do .env.example"
fi

# Atualiza .env com IPs detectados
sed -i "s/^DB_SERVER=.*/DB_SERVER=$HOST_IP/" .env
sed -i "s/^DB_PASSWORD=.*/DB_PASSWORD=YourStrong@Passw0rd/" .env
sed -i "s/^SQL_SA_PASSWORD=.*/SQL_SA_PASSWORD=YourStrong@Passw0rd/" .env
sed -i "s/^REDIS_HOST=.*/REDIS_HOST=$HOST_IP/" .env
sed -i "s/^CHROMA_HOST=.*/CHROMA_HOST=$HOST_IP/" .env

log ".env atualizado:"
grep -E '^(DB_SERVER|REDIS_HOST|CHROMA_HOST)=' .env

# -------------------------------------------------------------------
# 4. Inicia infraestrutura via Docker (SQL Server, Redis, Chroma)
# -------------------------------------------------------------------
log "Verificando containers de infraestrutura..."

# Função para iniciar container se não existir/rodando
ensure_container() {
    local name=$1
    local image=$2
    local port=$3
    shift 3
    local args=("$@")

    if docker ps --format '{{.Names}}' | grep -q "^${name}$"; then
        log "  $name já rodando"
    elif docker ps -a --format '{{.Names}}' | grep -q "^${name}$"; then
        log "  Iniciando $name existente..."
        docker start "$name" >/dev/null
    else
        log "  Criando $name..."
        docker run -d --name "$name" -p "$port:$port" "${args[@]}" "$image" >/dev/null
    fi
}

# Precisa do Docker Desktop rodando no Windows
if ! command -v docker &>/dev/null || ! docker info &>/dev/null; then
    warn "Docker não acessível no WSL. Inicie o Docker Desktop no Windows e habilite 'WSL 2 integration' nas configurações."
    warn "Pulando criação de containers. Você pode rodar manualmente:"
    echo "  docker run -d --name sqlserver -e ACCEPT_EULA=Y -e SA_PASSWORD=YourStrong@Passw0rd -p 1433:1433 mcr.microsoft.com/mssql/server:2022-latest"
    echo "  docker run -d --name redis -p 6379:6379 redis:7-alpine"
    echo "  docker run -d --name chroma -p 8001:8000 chromadb/chroma:0.5.0"
else
    ensure_container sqlserver mcr.microsoft.com/mssql/server:2022-latest 1433 \
        -e ACCEPT_EULA=Y -e SA_PASSWORD=YourStrong@Passw0rd -e MSSQL_PID=Developer
    ensure_container redis redis:7-alpine 6379
    ensure_container chroma chromadb/chroma:0.5.0 8000 \
        -e CHROMA_SERVER_HOST=0.0.0.0 -e CHROMA_SERVER_HTTP_PORT=8000 -e ANONYMIZED_TELEMETRY=False

    # Aguarda SQL Server ficar saudável
    log "Aguardando SQL Server ficar pronto (pode levar 30-60s)..."
    for i in {1..30}; do
        if docker exec sqlserver /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -P "YourStrong@Passw0rd" -Q "SELECT 1" &>/dev/null; then
            log "SQL Server pronto!"
            break
        fi
        sleep 2
        [[ $i -eq 30 ]] && warn "Timeout aguardando SQL Server"
    done
fi

# -------------------------------------------------------------------
# 5. Migrações + seed
# -------------------------------------------------------------------
log "Rodando migrações Alembic..."
alembic upgrade head

log "Criando superusuário..."
python -m scripts.create_superuser

log "Populando dados de teste..."
python -m scripts.seed_data

# -------------------------------------------------------------------
# 6. Instruções finais
# -------------------------------------------------------------------
cat <<EOF

${GREEN}==========================================${NC}
${GREEN}  SETUP CONCLUÍDO COM SUCESSO!${NC}
${GREEN}==========================================${NC}

${YELLOW}Próximos passos (abra 3 terminais WSL):${NC}

${GREEN}Terminal 1 - API:${NC}
  cd $PROJECT_DIR
  source .venv/bin/activate
  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

${GREEN}Terminal 2 - Worker Celery:${NC}
  cd $PROJECT_DIR
  source .venv/bin/activate
  celery -A app.workers.document_processor.celery_app worker --loglevel=info --concurrency=2

${GREEN}Terminal 3 - Beat (opcional, agendador):${NC}
  cd $PROJECT_DIR
  source .venv/bin/activate
  celery -A app.workers.document_processor.celery_app beat --loglevel=info

${YELLOW}URLs importantes:${NC}
  - Swagger UI:      http://localhost:8000/docs
  - ReDoc:           http://localhost:8000/redoc
  - Health Check:    http://localhost:8000/health
  - ChromaDB:        http://localhost:8001
  - Flower (monitor): docker run -d -p 5555:5555 mher/flower:2.0.1 --url_prefix=flower

${YELLOW}Credenciais de teste:${NC}
  admin / admin123
  financeiro / financeiro123
  fiscal / fiscal123
  contabil / contabil123
  dp / dp123
  atendimento / atend123

${YELLOW}Se der erro de conexão DB:${NC}
  - Verifique se Docker Desktop está rodando no Windows
  - Confirme 'WSL 2 integration' ativada nas configurações do Docker Desktop
  - Teste: docker exec sqlserver /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -P "YourStrong@Passw0rd" -Q "SELECT 1"

EOF