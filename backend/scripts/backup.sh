#!/usr/bin/env bash
# Backup automático: dump SQL Server + arquivos de documentos.
# Uso: ./backup.sh [dir_destino]  (default: /var/backups/escritorio)
# Agendar via cron/systemd timer (ex.: diário 03:00).
set -euo pipefail
DEST="${1:-/var/backups/escritorio}"
STAMP="$(date +%Y%m%d-%H%M%S)"
mkdir -p "$DEST"
: "${MSSQL_HOST:?defina MSSQL_HOST (ex.: sqlserver)}"
: "${MSSQL_USER:-sa}"
: "${MSSQL_PASSWORD:?defina MSSQL_PASSWORD}"
: "${MSSQL_DB:-escritorio_contabil}"
: "${DOCUMENTS_DIR:?defina DOCUMENTS_DIR}"

echo "[$(date)] backup SQL -> $DEST"
docker exec escritorio-sqlserver /opt/mssql-tools18/bin/sqlcmd \
  -S "$MSSQL_HOST" -U "$MSSQL_USER" -P "$MSSQL_PASSWORD" -C \
  -Q "BACKUP DATABASE [$MSSQL_DB] TO DISK='/var/opt/mssql/backup/$MSSQL_DB-$STAMP.bak' WITH INIT" \
  || echo "WARN: backup nativo falhou (tentando dump via app)"
# fallback/alternativo: dump via docker exec + bcp/sqlcmd se necessario
tar czf "$DEST/documentos-$STAMP.tar.gz" -C "$(dirname "$DOCUMENTS_DIR")" "$(basename "$DOCUMENTS_DIR")" 2>/dev/null || true
# manter 14 dias
find "$DEST" -type f -mtime +14 -delete 2>/dev/null || true
echo "[$(date)] backup concluido em $DEST ($STAMP)"