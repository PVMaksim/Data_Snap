#!/bin/bash
# Резервное копирование базы данных Video Summary Bot
# Использование: ./backup.sh [backup_dir]

set -euo pipefail

# Configuration
PROJECT_NAME="${PROJECT_NAME:-video-summary-bot}"
BACKUP_DIR="${1:-/opt/backups/${PROJECT_NAME}}"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/db_${DATE}.sql.gz"

# Load environment variables from .env if available
if [ -f ".env" ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Database connection from environment or defaults
DB_HOST="${DB_HOST:-localhost}"
DB_NAME="${POSTGRES_DB:-videosummary}"
DB_USER="${POSTGRES_USER:-postgres}"

echo "🔄 Starting backup for ${PROJECT_NAME}..."
echo "📁 Backup directory: ${BACKUP_DIR}"
echo "📦 Backup file: ${BACKUP_FILE}"

# Create backup directory
mkdir -p "${BACKUP_DIR}"

# Check if DATABASE_URL is set and extract connection info
if [ -n "${DATABASE_URL:-}" ]; then
    echo "🔗 Using DATABASE_URL"
    # Extract database name from URL if needed
    # Format: postgresql+asyncpg://user:pass@host:port/dbname
    DB_NAME=$(echo "${DATABASE_URL}" | sed -n 's|.*/||')
fi

# Perform backup using pg_dump from Docker container
echo "💾 Dumping database..."

# Try to get database connection from docker-compose service
if docker ps --format '{{.Names}}' | grep -q "${PROJECT_NAME}_db_1"; then
    # Database is in Docker
    echo "🐳 Using Docker PostgreSQL container"
    docker exec "${PROJECT_NAME}_db_1" pg_dump -U "${DB_USER}" "${DB_NAME}" | gzip > "${BACKUP_FILE}"
elif command -v pg_dump &> /dev/null; then
    # Use local pg_dump
    echo "📀 Using local pg_dump"
    PGPASSWORD="${POSTGRES_PASSWORD:-}" pg_dump -h "${DB_HOST}" -U "${DB_USER}" "${DB_NAME}" | gzip > "${BACKUP_FILE}"
else
    echo "❌ Error: pg_dump not found and no Docker container running"
    exit 1
fi

# Verify backup was created
if [ -f "${BACKUP_FILE}" ]; then
    BACKUP_SIZE=$(du -h "${BACKUP_FILE}" | cut -f1)
    echo "✅ Backup created successfully: ${BACKUP_FILE} (${BACKUP_SIZE})"
else
    echo "❌ Error: Backup file was not created"
    exit 1
fi

# Cleanup old backups (keep last 7 days)
echo "🧹 Cleaning up old backups..."
OLD_BACKUPS=$(find "${BACKUP_DIR}" -name "*.sql.gz" -mtime +7 | wc -l)
if [ "${OLD_BACKUPS}" -gt 0 ]; then
    find "${BACKUP_DIR}" -name "*.sql.gz" -mtime +7 -delete
    echo "🗑️  Deleted ${OLD_BACKUPS} old backup(s)"
else
    echo "ℹ️  No old backups to delete"
fi

# Optional: Send notification to Telegram
if [ -n "${BOT_TOKEN:-}" ] && [ -n "${ADMIN_TELEGRAM_ID:-}" ]; then
    echo "📱 Sending Telegram notification..."
    curl -s "https://api.telegram.org/bot${BOT_TOKEN}/sendMessage" \
      -d chat_id="${ADMIN_TELEGRAM_ID}" \
      -d text="✅ Бэкап выполнен: ${BACKUP_FILE} (${BACKUP_SIZE})" \
      > /dev/null || echo "⚠️  Failed to send Telegram notification"
fi

echo "🎉 Backup completed!"
