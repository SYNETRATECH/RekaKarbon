FROM node:24.23.0-alpine AS base
ENV PNPM_HOME="/pnpm"
ENV PATH="$PNPM_HOME:$PATH"
RUN corepack enable
WORKDIR /app

# ── Shared deps (dev and builder) ──
FROM base AS deps
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/frontend/package.json ./apps/frontend/
COPY apps/backend/package.json ./apps/backend/
COPY blockchain/package.json ./blockchain/
RUN pnpm install --frozen-lockfile

# ── Dev: Vite HMR dev server ──
FROM deps AS dev
COPY apps/frontend/ ./apps/frontend/
WORKDIR /app/apps/frontend
EXPOSE 5173
CMD ["pnpm", "run", "dev"]

# ── Prod build: React Router static SPA bundle ──
FROM deps AS builder
COPY apps/frontend/ ./apps/frontend/

ARG VITE_API_URL=/api
ARG VITE_USE_MOCK_DATA=false
ARG BASE_URL=/
ENV VITE_API_URL=$VITE_API_URL
ENV VITE_USE_MOCK_DATA=$VITE_USE_MOCK_DATA
ENV BASE_URL=$BASE_URL

RUN pnpm --filter ./apps/frontend build

# ── Prod: lightweight Nginx static SPA + /api reverse proxy ──
FROM nginx:1.31-alpine AS prod
COPY apps/frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/apps/frontend/build/client /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
  CMD wget --no-verbose --tries=1 --spider http://127.0.0.1/healthz || exit 1

CMD ["nginx", "-g", "daemon off;"]
