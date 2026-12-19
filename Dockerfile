# =========================================================================
# [P5-36] Containerization: Production Dockerfile (Phase 5 Deliverable)
# Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
# =========================================================================
# What needs to be built here (per CSAI 203 Phase 5 Delivery Guide):
# 1. Base image: FROM python:3.11-slim
# 2. Set PYTHONDONTWRITEBYTECODE=1, PYTHONUNBUFFERED=1, WORKDIR /app
# 3. Install system tools if needed (e.g., curl for HEALTHCHECK) and clean apt cache.
# 4. Copy src/requirements.txt first (for Docker layer caching) and run:
#    pip install --no-cache-dir -r src/requirements.txt
# 5. Copy project files: src/, deployment/schema.sql, deployment/seed.sql, deployment/.env.example
# 6. Create non-root user (recommended) and ensure /app/uploads/avatars, /app/uploads/banners,
#    and /app/deployment directories are writable.
# 7. Set default non-sensitive ENV vars:
#    FLASK_ENV=production, DATABASE_PATH=/app/deployment/zewail_pulse.db, UPLOAD_FOLDER=/app/uploads
# 8. EXPOSE 5000
# 9. HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
#      CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health')"
# 10. CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "4", "src.app:create_app()"]
#     (Ensure SQLite concurrent writes work cleanly with gunicorn/threading.)
# =========================================================================
