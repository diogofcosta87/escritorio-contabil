# ==========================================
# Setup Windows - Escritorio Contabil API
# Rode no PowerShell
# ==========================================

$ErrorActionPreference = "Stop"

Write-Host '==========================================' -ForegroundColor Green
Write-Host '  SETUP WINDOWS - ESCRITORIO CONTABIL  ' -ForegroundColor Green
Write-Host '==========================================' -ForegroundColor Green

$PROJECT_DIR = 'C:\Projetos\escritorio-contabil\backend'
Set-Location $PROJECT_DIR

# Python do Hermes (ou encontra no PATH)
$PYTHON_EXE = $null
$pythonPaths = @(
    'C:\Users\diogo\AppData\Local\hermes\tools\python-3.14.9+20261021-win32-x64\python3.exe',
    'C:\Users\diogo\AppData\Local\hermes\tools\python-3.14.9+20261021-win32-x64\python.exe',
    'python3.exe',
    'python.exe'
)
foreach ($p in $pythonPaths) {
    if (Get-Command $p -ErrorAction SilentlyContinue) { $PYTHON_EXE = $p; break }
}
if (-not $PYTHON_EXE) { Write-Host '  ERRO: Python nao encontrado.' -ForegroundColor Red; exit 1 }
Write-Host "  Python: $PYTHON_EXE" -ForegroundColor Gray

$SA_PASS = $env:SQL_SA_PASSWORD
if (-not $SA_PASS -and (Test-Path ".env")) {
    foreach ($ln in Get-Content .env) {
        if ($ln -match '^SQL_SA_PASSWORD=(.*)$') { $SA_PASS = $Matches[1]; break }
    }
}
if (-not $SA_PASS) {
    Write-Host '  ERRO: defina SQL_SA_PASSWORD no .env ou no ambiente.' -ForegroundColor Red
    exit 1
}
$DB_NAME = 'escritorio_contabil'
$env:PYTHONPATH = $PROJECT_DIR

Write-Host '`n[1/6] Configurando .env...' -ForegroundColor Cyan
if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }
(Get-Content .env) -replace '^DB_SERVER=.*', 'DB_SERVER=localhost' | Set-Content .env
(Get-Content .env) -replace '^DB_PASSWORD=.*', "DB_PASSWORD=$SA_PASS" | Set-Content .env
(Get-Content .env) -replace '^SQL_SA_PASSWORD=.*', "SQL_SA_PASSWORD=$SA_PASS" | Set-Content .env
(Get-Content .env) -replace '^REDIS_HOST=.*', 'REDIS_HOST=localhost' | Set-Content .env
(Get-Content .env) -replace '^CHROMA_HOST=.*', 'CHROMA_HOST=localhost' | Set-Content .env
Write-Host '  .env configurado (localhost)' -ForegroundColor Green

Write-Host '`n[2/6] Verificando Docker...' -ForegroundColor Cyan
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { Write-Host '  ERRO: Docker nao encontrado.' -ForegroundColor Red; exit 1 }
if (-not (docker info 2>$null)) { Write-Host '  ERRO: Docker Desktop nao esta rodando.' -ForegroundColor Red; exit 1 }
Write-Host '  Docker Desktop rodando' -ForegroundColor Green

Write-Host '`n[3/6] Subindo containers...' -ForegroundColor Cyan
docker rm -f sqlserver, redis, chroma 2>$null | Out-Null

docker run -d --name sqlserver -e ACCEPT_EULA=Y -e SA_PASSWORD="$SA_PASS" -e MSSQL_PID=Developer -p 1433:1433 -v mssql-data:/var/opt/mssql mcr.microsoft.com/mssql/server:2022-latest | Out-Null
docker run -d --name redis -p 6379:6379 redis:7-alpine | Out-Null
docker run -d --name chroma -p 8001:8000 -e CHROMA_SERVER_HOST=0.0.0.0 -e CHROMA_SERVER_HTTP_PORT=8000 -e ANONYMIZED_TELEMETRY=False chromadb/chroma:0.5.0 | Out-Null
Write-Host '  Containers criados' -ForegroundColor Gray

Write-Host '  Aguardando SQL Server...' -ForegroundColor Yellow
$ready = $false
for ($i = 1; $i -le 40; $i++) {
    Start-Sleep -Seconds 3
    try {
        docker exec sqlserver /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P $SA_PASS -C -Q 'SELECT 1' 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    } catch { }
    if ($i % 10 -eq 0) { Write-Host "    tentativa $i/40..." -ForegroundColor Gray }
}
if (-not $ready) { Write-Host '  ERRO: SQL Server nao subiu.' -ForegroundColor Red; docker logs sqlserver --tail 20 2>$null; exit 1 }
Write-Host '  SQL Server pronto!' -ForegroundColor Green

Write-Host '  Criando banco...' -ForegroundColor Gray
docker exec sqlserver /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P $SA_PASS -C -Q "IF DB_ID(N'$DB_NAME') IS NULL CREATE DATABASE $DB_NAME;" 2>$null | Out-Null
Write-Host '  Banco pronto' -ForegroundColor Gray

Write-Host '`n[4/6] Rodando migrações Alembic...' -ForegroundColor Cyan
& $PYTHON_EXE -m alembic -c alembic.ini upgrade head
if ($LASTEXITCODE -ne 0) { Write-Host '  ERRO: falha nas migracoes.' -ForegroundColor Red; exit 1 }
Write-Host '  Migracoes aplicadas' -ForegroundColor Green

Write-Host '`n[5/6] Criando superusuario...' -ForegroundColor Cyan
& $PYTHON_EXE -m app.scripts.create_superuser
if ($LASTEXITCODE -ne 0) { Write-Host '  ERRO: falha ao criar superusuario.' -ForegroundColor Red; exit 1 }
Write-Host '  Superusuario admin criado (admin / admin123)' -ForegroundColor Green

Write-Host '`n[6/6] Populando dados de teste...' -ForegroundColor Cyan
& $PYTHON_EXE -m app.scripts.seed_data
if ($LASTEXITCODE -ne 0) { Write-Host '  ERRO: falha ao popular dados.' -ForegroundColor Red; exit 1 }
Write-Host '  Dados populados' -ForegroundColor Green

Write-Host '`n==========================================' -ForegroundColor Green
Write-Host '  SETUP CONCLUIDO COM SUCESSO!        ' -ForegroundColor Green
Write-Host '==========================================' -ForegroundColor Green
Write-Host "`nSubir a API:" -ForegroundColor Yellow
Write-Host "  cd $PROJECT_DIR" -ForegroundColor Gray
Write-Host "  & $PYTHON_EXE -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000" -ForegroundColor Gray
Write-Host "`nURLs: /docs  /health  /health/db" -ForegroundColor Gray
Write-Host "Credenciais: admin/admin123, financeiro/financeiro123, fiscal/fiscal123, contabil/contabil123, dp/dp123, atendimento/atendimento123" -ForegroundColor Gray