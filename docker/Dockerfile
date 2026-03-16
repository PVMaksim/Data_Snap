# Video Summary Bot — Dockerfile
# Python 3.12 с необходимыми зависимостями для Whisper и обработки видео

FROM python:3.12-slim

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Для Whisper и обработки аудио
    ffmpeg \
    # Для yt-dlp
    wget \
    ca-certificates \
    # Для сборки Python пакетов
    build-essential \
    # Для health check
    curl \
    # Очистка кэша
    && rm -rf /var/lib/apt/lists/*

# Создаём директорию приложения
WORKDIR /app

# Создаём директорию для медиа файлов
RUN mkdir -p /app/media

# Копируем requirements сначала для кэширования слоёв
COPY requirements.txt .

# Устанавливаем Python зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Копируем исходный код
COPY src/ ./src/
COPY frontend/ ./frontend/

# Открываем порт для FastAPI
EXPOSE 8000

# Команда по умолчанию — запуск FastAPI через uvicorn
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
