#!/usr/bin/env bash
set -e
celery -A app.tasks.celery_app worker --loglevel=INFO --concurrency=1
