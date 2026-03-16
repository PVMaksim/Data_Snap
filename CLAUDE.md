# CLAUDE.md — Video Summary Bot

## Стек
- Язык: Python 3.12
- Фреймворк: FastAPI 0.110+ + Celery 5.x
- БД: PostgreSQL 16 (внешний на сервере)
- Кэш/очереди: Redis 7 (Docker)
- Инфраструктура: Docker, Docker Compose, GitHub Actions, VPS (Ubuntu 22.04)
- ML: Whisper (транскрипция), yt-dlp (загрузка видео)
- LLM: Groq API (основной), Anthropic Claude (fallback)

## Архитектура
Веб-сервис для автоматического пересказа YouTube-видео и загруженных файлов.
- Frontend: статический HTML + Tailwind CSS + vanilla JS
- Backend: FastAPI REST API + Celery workers для фоновой обработки
- Асинхронная обработка задач через Redis broker

## Правила написания кода
- Все функции должны иметь docstrings (на английском)
- Комментарии к бизнес-логике: на русском
- Никаких «магических чисел» — только именованные константы
- Всегда обрабатывать исключения через try/except
- Модульная структура: один файл = одна ответственность
- Все API-ключи и секреты — только через переменные окружения

## Инструкции для ИИ (совместимость с семантической индексацией)
- Держать код модульным для семантической индексации
- Чёткие, описательные имена функций и переменных (на английском)
- Документировать все публичные интерфейсы
- Типизация через typing модуль Python

## Структура проекта
```
video-summary-bot/
├── src/
│   ├── main.py              # FastAPI приложение
│   ├── worker.py            # Celery worker
│   ├── config.py            # Pydantic Settings
│   ├── database.py          # Подключение к БД
│   ├── models.py            # SQLAlchemy модели
│   ├── schemas.py           # Pydantic схемы
│   └── services/
│       ├── downloader.py    # yt-dlp
│       ├── transcriber.py   # Whisper
│       └── summarizer.py    # Groq/Claude
├── frontend/                # Статика
├── docker/                  # Dockerfile
├── scripts/                 # Скрипты
└── tests/                   # Тесты
```
