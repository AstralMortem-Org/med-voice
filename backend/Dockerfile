FROM python:3.13-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache --python-preference only-system

FROM python:3.13-slim
RUN useradd -u 1000 app && install -d -o app /data
WORKDIR /app
COPY --from=build /app/.venv .venv
COPY src src
ENV PATH=/app/.venv/bin:$PATH PYTHONPATH=/app/src PYTHONUNBUFFERED=1 \
    DEBUG=0 MEDIA_DIR=/data/media MODELS_DIR=/data/models \
    HF_HOME=/data/models HF_HUB_DISABLE_TELEMETRY=1
USER app
VOLUME /data
EXPOSE 8000
HEALTHCHECK --start-period=60s --interval=30s \
    CMD python -c "import urllib.request as r; r.urlopen('http://localhost:8000/api/health', timeout=5)"
ENTRYPOINT ["python", "-m", "cli"]
CMD ["runserver"]
