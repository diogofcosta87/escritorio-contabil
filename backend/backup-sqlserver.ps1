# ==========================================
# Backup automatico do SQL Server (Escritorio Contabil)
# Roda no host Windows, faz backup dentro do container e copia para ./backups
# ==========================================

$ErrorActionPreference = "Stop"

$PROJECT_DIR = "C:\Projetos\escritorio-contabil\backend"
$SA_PASS = $env:SQL_SA_PASSWORD
if (-not $SA_PASS -and (Test-Path (Join-Path $PROJECT_DIR ".env"))) {
    foreach ($ln in Get-Content (Join-Path $PROJECT_DIR ".env")) {
        if ($ln -match '^SQL_SA_PASSWORD=(.*)$') { $SA_PASS = $Matches[1]; break }
    }
}
if (-not $SA_PASS) {
    Write-Host "ERRO: defina SQL_SA_PASSWORD no .env ou no ambiente" -ForegroundColor Red
    exit 1
}
$backupDir = Join-Path $PROJECT_DIR "backups"
$retentionDays = 14

New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

$date = Get-Date -Format "yyyyMMdd_HHmmss"
$fileName = "escritorio_contabil_$date.bak"
$containerPath = "/var/opt/mssql/backup/$fileName"

Write-Host "[" + (Get-Date -Format "HH:mm:ss") + "] Iniciando backup..."

# Garante a pasta dentro do container (volume)
docker exec sqlserver /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P $SA_PASS -C -Q "IF NOT EXISTS (SELECT 1 FROM master.sys.directories WHERE name='/var/opt/mssql/backup') EXEC('CREATE DIRECTORY /var/opt/mssql/backup')" 2>$null | Out-Null

# Backup no banco (dentro do container/volume)
docker exec sqlserver /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P $SA_PASS -C -Q "BACKUP DATABASE escritorio_contabil TO DISK='$containerPath' WITH INIT, COMPRESSION" 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERRO: falhou o BACKUP no SQL Server." -ForegroundColor Red
    exit 1
}

# Copia para o host
docker cp "sqlserver:$containerPath" (Join-Path $backupDir $fileName) | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERRO: falhou ao copiar backup para o host." -ForegroundColor Red
    exit 1
}

# Retenção: apaga backups com mais de N dias
Get-ChildItem $backupDir -Filter "*.bak" |
    Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-$retentionDays) } |
    Remove-Item -Force -ErrorAction SilentlyContinue

$sizeMB = [math]::Round((Get-Item (Join-Path $backupDir $fileName)).Length / 1MB, 2)
Write-Host "OK: backup salvo em backups\$fileName ($sizeMB MB)" -ForegroundColor Green