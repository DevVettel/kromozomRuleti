# Kromozom Ruleti — tek imaj (ADR-03).
# Not: Frontend eklendiğinde başa bir Node derleme aşaması gelecek ve derlenmiş
# frontend/dist bu imaja kopyalanacak. Şimdilik yalnızca backend.

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Önce bağımlılık tanımı: kaynak kod değişince bu katman önbellekten gelir.
COPY pyproject.toml ./
COPY src/backend ./src/backend
RUN pip install .

# Root olmayan kullanıcıyla çalış
RUN useradd --create-home --uid 1000 app
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/health', timeout=4)"

# Render PORT değişkenini kendisi verir; yerelde 8000 kullanılır.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
