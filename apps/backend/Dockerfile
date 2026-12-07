FROM node:24.15.0-bookworm-slim AS base
ENV PNPM_HOME="/pnpm"
ENV PATH="$PNPM_HOME:$PATH"
RUN corepack enable
WORKDIR /app

# ── Shared deps (dev, migrate, and builder) ──
FROM base AS deps
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/frontend/package.json ./apps/frontend/
COPY apps/backend/package.json ./apps/backend/
COPY blockchain/package.json ./blockchain/
RUN pnpm install --frozen-lockfile

# ── Dev: hot-reload via nest start --watch ──
FROM deps AS dev
COPY apps/backend/ ./apps/backend/
COPY ml/models/ ./ml/models/
RUN pnpm --filter ./apps/backend prisma:generate
WORKDIR /app/apps/backend
EXPOSE 3000
CMD ["pnpm", "run", "start:dev"]

# ── Migrate: one-shot Prisma schema migration runner ──
FROM deps AS migrate
COPY apps/backend/prisma ./apps/backend/prisma
COPY apps/backend/prisma.config.ts ./apps/backend/prisma.config.ts
WORKDIR /app/apps/backend
CMD ["pnpm", "run", "prisma:migrate:deploy"]

# ── Prod build: generate Prisma Client & compile TypeScript ──
FROM deps AS builder
COPY apps/backend/ ./apps/backend/
RUN pnpm --filter ./apps/backend prisma:generate
RUN pnpm --filter ./apps/backend build

# ── Prod: compiled dist, Prisma runtime, ONNX models & uv Python ML retrain runtime ──
FROM base AS prod
WORKDIR /app
ENV NODE_ENV=production
ENV PORT=3000
ENV NODE_OPTIONS="--max-old-space-size=768"
ENV UV_PYTHON_INSTALL_DIR="/opt/uv-python"
ENV UV_CACHE_DIR="/tmp/uv-cache"

# Install uv static binaries for continuous ML retraining (MlRetrainingService)
COPY --from=ghcr.io/astral-sh/uv:0.10.4 /uv /uvx /usr/local/bin/

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/backend/package.json ./apps/backend/
COPY apps/backend/prisma ./apps/backend/prisma
COPY apps/backend/prisma.config.ts ./apps/backend/prisma.config.ts
RUN pnpm install --frozen-lockfile --prod --filter ./apps/backend --ignore-scripts

# Copy generated Prisma client and compiled NestJS bundle from builder
COPY --from=builder /app/node_modules/.pnpm /app/node_modules/.pnpm
COPY --from=builder /app/apps/backend/dist ./apps/backend/dist
COPY --from=builder /app/apps/backend/src/storage ./apps/backend/src/storage

# Copy Python ML workspace & pre-install rekakarbon-ml virtual environment
COPY .python-version pyproject.toml uv.lock ./
COPY ml/pyproject.toml ./ml/
COPY scripts/actions/pyproject.toml ./scripts/actions/
COPY ml/src ./ml/src
COPY ml/data ./ml/data
COPY ml/models ./ml/models-seed
RUN uv sync --frozen --no-dev --package rekakarbon-ml \
  && rm -rf /tmp/uv-cache \
  && mkdir -p /app/ml/models /app/ml/data/production \
  && cp -a /app/ml/models-seed/. /app/ml/models/

COPY apps/backend/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh \
  && chown -R node:node /app /opt/uv-python

USER node

EXPOSE 3000
WORKDIR /app/apps/backend

HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=5 \
  CMD node -e "require('http').get('http://127.0.0.1:' + (process.env.PORT || 3000) + '/health', r => process.exit(r.statusCode >= 200 && r.statusCode < 400 ? 0 : 1)).on('error', () => process.exit(1))"

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["node", "dist/main"]
