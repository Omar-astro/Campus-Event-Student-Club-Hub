# =========================================================================
# [P5-36] Containerization: Production Dockerfile (Phase 5 Deliverable)
# Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
# =========================================================================

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    FLASK_ENV=production \
    DATABASE_PATH=/app/deployment/zewail_pulse.db \
    UPLOAD_FOLDER=/app/uploads

WORKDIR /app

COPY src/requirements.txt ./src/requirements.txt

RUN pip install --no-cache-dir -r src/requirements.txt

COPY src/ ./src/

COPY deployment/schema.sql deployment/schema_v2_evolution.sql deployment/seed.sql deployment/.env.example ./deployment/

RUN mkdir -p /app/uploads/avatars /app/uploads/banners /app/uploads/posters \
    && python -c "from src.db import init_db; init_db('/app/deployment/zewail_pulse.db', '/app/deployment/schema.sql', '/app/deployment/seed.sql')"

RUN groupadd --system appuser \
    && useradd --system --gid appuser --no-create-home appuser \
    && chown -R appuser:appuser /app/uploads /app/deployment

USER appuser

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health')"

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "4", "src.app:create_app()"]
