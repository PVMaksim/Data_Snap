#!/bin/bash
# Проверка состояния сервиса Video Summary Bot
# Использование: ./health_check.sh

set -euo pipefail

PROJECT_NAME="${PROJECT_NAME:-video-summary-bot}"
HEALTH_URL="${HEALTH_URL:-http://localhost:8000/api/health}"

echo "🏥 Health Check для ${PROJECT_NAME}"
echo "================================"

# Check Docker containers
echo ""
echo "🐳 Docker контейнеры:"
if command -v docker &> /dev/null; then
    docker-compose ps 2>/dev/null || echo "⚠️  docker-compose not available or not in project directory"
else
    echo "❌ Docker not installed"
fi

# Check API health endpoint
echo ""
echo "🌐 API Health Check:"
if command -v curl &> /dev/null; then
    HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "${HEALTH_URL}" 2>/dev/null || echo "000")

    if [ "${HTTP_STATUS}" = "200" ]; then
        echo "✅ API здоров (${HTTP_STATUS})"
        curl -s "${HEALTH_URL}" | python3 -m json.tool 2>/dev/null || curl -s "${HEALTH_URL}"
    elif [ "${HTTP_STATUS}" = "000" ]; then
        echo "❌ API недоступен (нет соединения)"
    else
        echo "❌ API вернул ошибку (${HTTP_STATUS})"
    fi
else
    echo "⚠️  curl not installed"
fi

# Check Redis connection
echo ""
echo "📀 Redis Check:"
if command -v docker &> /dev/null; then
    if docker ps --format '{{.Names}}' | grep -q "${PROJECT_NAME}_redis_1"; then
        echo "✅ Redis контейнер запущен"
        docker exec "${PROJECT_NAME}_redis_1" redis-cli ping 2>/dev/null || echo "⚠️  Redis не отвечает на ping"
    else
        echo "⚠️  Redis контейнер не найден"
    fi
fi

# Check disk space
echo ""
echo "💾 Дисковое пространство:"
df -h / 2>/dev/null | tail -1 | awk '{print "Использовано: " $3 " (" $5 " свободно)"}' || echo "⚠️  Не удалось проверить"

# Check media directory
echo ""
echo "📁 Media directory:"
if [ -d "./media" ]; then
    MEDIA_SIZE=$(du -sh ./media 2>/dev/null | cut -f1)
    MEDIA_FILES=$(find ./media -type f 2>/dev/null | wc -l)
    echo "✅ Media: ${MEDIA_SIZE}, файлов: ${MEDIA_FILES}"
else
    echo "ℹ️  Media directory не существует"
fi

# Check for failed tasks in database (if accessible)
echo ""
echo "📊 Статус задач (из БД):"
if command -v docker &> /dev/null && docker ps --format '{{.Names}}' | grep -q "${PROJECT_NAME}_backend_1"; then
    docker exec "${PROJECT_NAME}_backend_1" python3 -c "
import asyncio
from src.database import async_session_maker
from src.models import VideoTask, TaskStatus
from sqlalchemy import select, func

async def check():
    async with async_session_maker() as session:
        result = await session.execute(
            select(VideoTask.status, func.count()).group_by(VideoTask.status)
        )
        for status, count in result.all():
            print(f'  {status}: {count}')

asyncio.run(check())
" 2>/dev/null || echo "⚠️  Не удалось получить статистику"
else
    echo "⚠️  Backend контейнер не запущен"
fi

echo ""
echo "================================"
echo "✅ Health Check завершён"
