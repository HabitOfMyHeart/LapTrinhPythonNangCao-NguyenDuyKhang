FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY migrations ./migrations
COPY config.py wsgi.py ./
COPY scripts/docker-entrypoint.sh ./scripts/docker-entrypoint.sh

RUN groupadd --system techhub \
    && useradd --system --gid techhub --create-home techhub \
    && mkdir -p /app/storage/uploads /app/.local \
    && chown -R techhub:techhub /app/storage /app/.local \
    && chmod +x /app/scripts/docker-entrypoint.sh

USER techhub

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import sys, urllib.request; r = urllib.request.urlopen('http://127.0.0.1:5000/api/v1/health', timeout=4); sys.exit(0 if r.status == 200 else 1)"

ENTRYPOINT ["./scripts/docker-entrypoint.sh"]
