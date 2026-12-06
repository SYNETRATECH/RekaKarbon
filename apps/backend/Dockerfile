FROM node:24.15.0-alpine AS base
ENV PNPM_HOME="/pnpm"
ENV PATH="$PNPM_HOME:$PATH"
RUN corepack enable
WORKDIR /app

# ── Shared deps (both dev and prod) ──
FROM base AS deps
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/frontend/package.json ./apps/frontend/
COPY apps/backend/package.json ./apps/backend/
RUN pnpm install --frozen-lockfile

# ── Dev: hot-reload via nest start --watch ──
FROM deps AS dev
WORKDIR /app/apps/backend
COPY apps/backend/ ./
EXPOSE 3001
CMD ["pnpm", "run", "start:dev"]

# ── Prod build: compile TypeScript ──
FROM deps AS builder
COPY apps/backend/ ./apps/backend/
RUN pnpm --filter ./apps/backend build

# ── Prod: compiled dist only ──
FROM base AS prod
WORKDIR /app
ENV NODE_ENV=production
ENV PORT=3001

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/backend/package.json ./apps/backend/
RUN pnpm install --frozen-lockfile --prod --ignore-scripts

COPY --from=builder /app/apps/backend/dist ./apps/backend/dist

EXPOSE 3001
WORKDIR /app/apps/backend
CMD ["node", "dist/main"]