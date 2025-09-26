# Reuse backend image to keep deps consistent
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg tesseract-ocr libgl1 libglib2.0-0 gcc g++ build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY ../backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY ../backend/app /app/app
COPY start_worker.sh /app/start_worker.sh
RUN chmod +x /app/start_worker.sh

CMD ["/bin/bash", "/app/start_worker.sh"]
