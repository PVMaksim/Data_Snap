# MEMORY.md — Video Summary Bot

## Последняя сессия: 2026-03-14
### Сделано
- [x] Создана структура проекта
- [x] Инициализирован Git репозиторий
- [x] Созданы файлы контекста (CLAUDE.md, MEMORY.md, README.md)
- [x] Созданы .env.example и .gitignore
- [x] Создан docker-compose.yml и Dockerfile
- [x] Реализован FastAPI app (main.py, config.py)
- [x] Созданы модели БД (models.py, database.py)
- [x] Реализован сервис downloader.py (yt-dlp)
- [x] Реализован сервис transcriber.py (Whisper)
- [x] Реализован сервис summarizer.py (Groq API + Anthropic fallback)
- [x] Настроен Celery worker (worker.py)
- [x] Созданы API endpoints (routers/tasks.py)
- [x] Создан фронтенд (HTML + Tailwind + JS)
- [x] Настроен CI/CD (GitHub Actions)
- [x] Созданы скрипты (backup.sh, health_check.sh)

### Проблемы / Баги
- Пока нет (требуется тестирование)

### Принятые решения
- Статический фронтенд без фреймворка (HTML + Tailwind CDN + vanilla JS)
- Whisper локально для бесплатной транскрипции
- Groq API как основной LLM (бесплатный tier, mixtral-8x7b)
- Anthropic Claude как fallback
- PostgreSQL существующий на сервере (не в Docker)
- Celery для асинхронной обработки задач
- Redis в Docker для broker

## Следующая сессия
- [ ] Настроить .env с реальными значениями
- [ ] Запустить docker-compose up --build
- [ ] Протестировать загрузку YouTube видео
- [ ] Протестировать загрузку файлов
- [ ] Проверить работу всех режимов пересказа
- [ ] Настроить деплой на VPS

## Известный технический долг
- Требуется добавить пагинацию на фронтенде для истории
- Требуется добавить аутентификацию для production
- Требуется оптимизировать обработку длинных видео (>1 часа)
