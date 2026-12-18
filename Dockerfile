## Multi-stage build for Reflex app on Azure App Service (Linux Container)
# Base builder image with Node/Bun for frontend compilation
FROM python:3.13-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    PIP_DEFAULT_TIMEOUT=100

WORKDIR /app

# System deps: build-essential for Python packages, curl for Bun install,
# unzip for any archive extraction, Node.js via Bun
RUN apt-get update && apt-get install -y build-essential curl unzip && rm -rf /var/lib/apt/lists/*

# Install Bun (includes Node.js)
RUN curl -fsSL https://bun.sh/install | bash
ENV PATH="/root/.bun/bin:${PATH}"

# Copy only dependency manifests first (better layer caching)
COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt --prefix /install

# Copy application source for compilation
COPY rxconfig.py ./
COPY sample_reflex ./sample_reflex
COPY assets ./assets

# Compile frontend (generates .web/ with production build)
RUN python -m reflex compile

# Runtime image - minimal Python only, no Node/Bun needed
FROM python:3.13-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Copy installed site-packages from builder
COPY --from=builder /install /usr/local

# Copy application source
COPY rxconfig.py README.md ./
COPY sample_reflex ./sample_reflex
COPY assets ./assets

# Copy prebuilt frontend from builder
COPY --from=builder /app/.web ./.web

# Expose the default Reflex port (can override with PORT env in Azure)
EXPOSE 3000

# Healthcheck (optional lightweight TCP check)
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import socket,sys; s=socket.socket(); \
  s.settimeout(2); \
  (s.connect(('127.0.0.1',3000)) and sys.exit(0)) if True else sys.exit(1)" || exit 1

# Azure App Service sets PORT env var; default to 3000 for local/prod.
# Use --single-port to run frontend+backend on the same port (required for Azure).
CMD python -m reflex run --env prod --single-port ${PORT:-3000}