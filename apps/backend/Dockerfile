FROM node:24.15.0-alpine AS base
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

# ── Prod: compiled dist, Prisma runtime, and ONNX models ──
FROM base AS prod
WORKDIR /app
ENV NODE_ENV=production
ENV PORT=3000
ENV NODE_OPTIONS="--max-old-space-size=768"

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/backend/package.json ./apps/backend/
COPY apps/backend/prisma ./apps/backend/prisma
COPY apps/backend/prisma.config.ts ./apps/backend/prisma.config.ts
RUN pnpm install --frozen-lockfile --prod --filter ./apps/backend --ignore-scripts

# Copy generated Prisma client and compiled NestJS bundle from builder
COPY --from=builder /app/node_modules/.pnpm /app/node_modules/.pnpm
COPY --from=builder /app/apps/backend/dist ./apps/backend/dist
COPY --from=builder /app/apps/backend/src/storage ./apps/backend/src/storage

# Copy trained ONNX anomaly detection model for runtime inference
COPY ml/models/ ./ml/models/

RUN chown -R node:node /app
USER node

EXPOSE 3000
WORKDIR /app/apps/backend

HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=5 \
  CMD node -e "require('http').get('http://127.0.0.1:' + (process.env.PORT || 3000) + '/health', r => process.exit(r.statusCode >= 200 && r.statusCode < 400 ? 0 : 1)).on('error', () => process.exit(1))"

CMD ["node", "dist/main"]
