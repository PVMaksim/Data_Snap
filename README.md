# Video Summary Bot

Веб-сервис для автоматического пересказа YouTube-видео и загруженных видеофайлов. Простой аналог Google NotebookLM.

## Возможности

- 📺 **YouTube-ссылки** — вставьте ссылку и получите пересказ
- 📁 **Загрузка файлов** — MP4, MKV, AVI, MOV до 500 МБ
- 🎯 **3 режима** — краткий, подробный, ключевые мысли
- 🌍 **Мультиязычность** — автоопределение языка видео
- ⚡ **Быстро** — обработка 10 мин видео за ~5 минут

## Быстрый старт (локально)

```bash
# Клонировать репозиторий
git clone <repository-url>
cd video-summary-bot

# Скопировать переменные окружения
cp .env.example .env
# Отредактировать .env — добавить GROQ_API_KEY и DATABASE_URL

# Запустить сервисы
docker-compose up --build
```

Сервис доступен по адресу: http://localhost:8000

## Деплой на VPS

```bash
# Выполняется автоматически через GitHub Actions при пуше в main
# Вручную:
ssh user@vps "cd /opt/video-summary-bot && docker-compose pull && docker-compose up -d"
```

## Переменные окружения

Все необходимые переменные и их описание — в файле `.env.example`.

Основные:
- `DATABASE_URL` — подключение к PostgreSQL
- `REDIS_URL` — подключение к Redis
- `GROQ_API_KEY` — API ключ Groq для LLM
- `WHISPER_MODEL` — модель Whisper (tiny/base/medium/large)

## Архитектура

```
┌─────────────┐      ┌─────────────────────┐      ┌─────────────┐
│ Пользователь│ ──→  │  Video Summary Bot  │ ──→  │   YouTube   │
└─────────────┘      └─────────────────────┘      └─────────────┘
                              │
                              ↓
                       ┌─────────────┐
                       │  Groq API   │
                       └─────────────┘
```

## Стек

| Компонент | Технология |
|-----------|------------|
| Frontend | HTML + Tailwind CSS + JS |
| Backend | FastAPI + Python 3.12 |
| Очереди | Celery + Redis |
| БД | PostgreSQL 16 |
| Транскрипция | Whisper |
| LLM | Groq API |

## Документация API

После запуска API документация доступна:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Лицензия

MIT
