# ==========================================
# Setup Windows - Escritorio Contabil (Docker Compose)
# Rode no PowerShell. Docker Desktop precisa estar rodando.
# Sobe a stack inteira (sqlserver, redis, chroma, api, worker, beat, flower),
# roda migracoes/superusuario/seed e deixa worker+beat no ar (Beat agenda
# criar_rascunhos_diario 08:00, que popula rascunhos a partir da regua).
# ==========================================
$ErrorActionPreference = "Stop"

Write-Host '==========================================' -ForegroundColor Green
Write-Host '  SETUP WINDOWS - ESCRITORIO CONTABIL (DOCKER)' -ForegroundColor Green
Write-Host '==========================================' -ForegroundColor Green

$PROJECT_DIR = 'C:\Projetos\escritorio-contabil\backend'
Set-Location $PROJECT_DIR

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { Write-Host 'ERRO: Docker nao encontrado.' -ForegroundColor Red; exit 1 }
if (-not (docker info 2>$null)) { Write-Host 'ERRO: Docker Desktop nao esta rodando.' -ForegroundColor Red; exit 1 }
Write-Host '  Docker Desktop rodando' -ForegroundColor Green

# --- .env: preserva segredos existentes; preenche faltantes ---
Write-Host '`n[1/6] Configurando .env...' -ForegroundColor Cyan
if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }
function Set-Env([string]$k, [string]$v) {
    $c = Get-Content .env
    if ($c -match "^$k=") { $c = $c -replace "^$k=.*", "$k=$v" } else { $c += "$k=$v" }
    Set-Content .env $c
}
function Get-Env([string]$k) {
    $ln = Get-Content .env | Select-String "^$k=(.*)$"
    if ($ln) { return $ln.Matches[0].Groups[1].Value } else { return $null }
}
$sa = Get-Env 'SQL_SA_PASSWORD'
if (-not $sa) { $sa = 'YourStrong@Passw0rd'; Set-Env 'SQL_SA_PASSWORD' $sa }
$sk = Get-Env 'SECRET_KEY'
if (-not $sk -or $sk.Length -lt 32) {
    $sk = -join ((1..48) | ForEach-Object { '{0:x}' -f (Get-Random -Max 16) })
    Set-Env 'SECRET_KEY' $sk
    Write-Host '  SECRET_KEY ausente/fraco -> gerada' -ForegroundColor Yellow
}
# No container Docker, documentos ficam em /app/uploads (volume ./uploads).
# Para execucao host (sem Docker), ajuste para o caminho Windows desejado.
Set-Env 'DB_SERVER' 'sqlserver'
Set-Env 'REDIS_HOST' 'redis'
Set-Env 'CHROMA_HOST' 'chroma'
Set-Env 'CELERY_BROKER_URL' 'redis://redis:6379/0'
Set-Env 'CELERY_RESULT_BACKEND' 'redis://redis:6379/1'
Set-Env 'DOCUMENTS_DIR' '/app/uploads'
Write-Host '  .env OK (SQL_SA_PASSWORD, SECRET_KEY, DOCUMENTS_DIR=/app/uploads)' -ForegroundColor Green

# --- Build (deps do pyproject, inclui PyJWT/aioodbc/greenlet/celery) ---
Write-Host '`n[2/6] Build da imagem (deps)...' -ForegroundColor Cyan
docker compose build api worker beat
if ($LASTEXITCODE -ne 0) { Write-Host '  ERRO: build falhou.' -ForegroundColor Red; exit 1 }
Write-Host '  Build OK' -ForegroundColor Green

# --- Subir stack ---
Write-Host '`n[3/6] Subindo stack...' -ForegroundColor Cyan
docker compose up -d
if ($LASTEXITCODE -ne 0) { Write-Host '  ERRO: up falhou.' -ForegroundColor Red; exit 1 }
Write-Host '  Stack subindo (infra + api + worker + beat + flower)' -ForegroundColor Gray

Write-Host '  Aguardando SQL Server...' -ForegroundColor Yellow
$ready = $false
for ($i = 1; $i -le 40; $i++) {
    Start-Sleep -Seconds 3
    docker compose exec -T sqlserver /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -P $sa -Q 'SELECT 1' 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
}
if (-not $ready) { Write-Host '  ERRO: SQL Server nao respondeu.' -ForegroundColor Red; docker compose logs sqlserver --tail 20; exit 1 }
Write-Host '  SQL Server pronto' -ForegroundColor Green

# --- Migracoes + superusuario + seed (dentro do container api) ---
Write-Host '`n[4/6] Migracoes + superusuario + seed...' -ForegroundColor Cyan
docker compose exec -T api alembic upgrade head
if ($LASTEXITCODE -ne 0) { Write-Host '  ERRO: migracoes.' -ForegroundColor Red; exit 1 }
docker compose exec -T api python -m app.scripts.create_superuser
if ($LASTEXITCODE -ne 0) { Write-Host '  ERRO: superusuario.' -ForegroundColor Red; exit 1 }
docker compose exec -T api python -m app.scripts.seed_data
if ($LASTEXITCODE -ne 0) { Write-Host '  ERRO: seed.' -ForegroundColor Red; exit 1 }
Write-Host '  Migracoes/superusuario/seed OK' -ForegroundColor Green

Write-Host "`n[5/6] Worker/Beat no ar..." -ForegroundColor Cyan
Write-Host '  Beat agenda criar_rascunhos_diario 08:00 (popula rascunhos da regua, sem enviar).' -ForegroundColor Gray
Write-Host '  Testar agora:' -ForegroundColor Gray
Write-Host '    docker compose exec worker python -c "from app.workers.document_processor import criar_rascunhos_regra; print(criar_rascunhos_regra())"' -ForegroundColor DarkGray

Write-Host "`n[6/6] Concluido." -ForegroundColor Cyan
Write-Host '==========================================' -ForegroundColor Green
Write-Host '  SETUP CONCLUIDO' -ForegroundColor Green
Write-Host '==========================================' -ForegroundColor Green
Write-Host "`nURLs: http://localhost:8000/docs   /health   /health/db" -ForegroundColor Yellow
Write-Host 'Flower: http://localhost:5555/flower  (admin/admin)' -ForegroundColor Yellow
Write-Host 'Credenciais: admin/admin123, financeiro/financeiro123, fiscal/fiscal123, contabil/contabil123, dp/dp123, atendimento/atendimento123' -ForegroundColor Gray
Write-Host "`nRascunhos: abra o painel > Rascunhos (aprove/recuse; nao envia sozinho)." -ForegroundColor Yellow
Write-Host 'DOCUMENTS_DIR: /app/uploads no container (volume ./uploads). Linux/producao: ajuste por ambiente.' -ForegroundColor Gray