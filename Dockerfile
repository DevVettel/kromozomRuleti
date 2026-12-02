# Kromozom Ruleti — tek imaj, iki aşama (ADR-03).
# 1) Node aşaması React uygulamasını derler.
# 2) Python aşaması FastAPI'yi çalıştırır ve derlenmiş frontend'i statik olarak sunar.

# ---------- 1. aşama: frontend derlemesi ----------
FROM node:22-slim AS frontend

WORKDIR /build

# Önce yalnızca bağımlılık tanımı: kaynak değişince npm ci katmanı önbellekten gelir.
COPY src/frontend/package.json src/frontend/package-lock.json ./
RUN npm ci

COPY src/frontend ./
RUN npm run build

# ---------- 2. aşama: çalışma zamanı ----------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Önce bağımlılık tanımı: kaynak kod değişince bu katman önbellekten gelir.
COPY pyproject.toml ./
COPY src/backend ./src/backend
RUN pip install .

# Derlenmiş frontend, config.frontend_dist_dir'in varsayılan göreli yoluna kopyalanır.
COPY --from=frontend /build/dist ./src/frontend/dist

# Root olmayan kullanıcıyla çalış
RUN useradd --create-home --uid 1000 app
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/health', timeout=4)"

# Render PORT değişkenini kendisi verir; yerelde 8000 kullanılır.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
