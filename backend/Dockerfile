FROM python:3.11-slim

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    tesseract-ocr \
    libgl1 \
    libglib2.0-0 \
    gcc g++ build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Requirements first (layer cache)
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# App code
COPY app /app/app

# Celery boot helper
RUN printf '#!/usr/bin/env bash\ncelery -A app.tasks.celery_app worker --loglevel=INFO --concurrency=1\n' > /app/worker_boot.sh \
    && chmod +x /app/worker_boot.sh

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
