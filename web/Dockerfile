# syntax=docker/dockerfile:1.7
#
# Web app image. Shared base, two targets:
#   base  -> Node 24 LTS, pnpm (via corepack), dependencies from pnpm-lock.yaml
#   dev   -> base + source; Vite dev server (docker compose, source bind-mounted)
#   build -> base + source; production build in /web/dist (CI check; Vercel builds the same way)

# Node 24.22.3 on Debian bookworm, pinned by digest so the OS never changes silently.
ARG NODE_IMAGE=node:24-bookworm-slim@sha256:dc26ae92c9fb15cf6b1d63e20f0944b2efe0f115b20e00be48fb23fceb061c54


# ---------------------------------------------------------------- base
FROM ${NODE_IMAGE} AS base

ENV LANG=C.UTF-8 \
    TZ=UTC \
    COREPACK_ENABLE_DOWNLOAD_PROMPT=0 \
    COREPACK_HOME=/opt/corepack

# corepack shims need root; everything after runs as the image's non-root "node" user (uid 1000)
RUN corepack enable \
    && mkdir -p /web /opt/corepack \
    && chown node:node /web /opt/corepack

USER node
WORKDIR /web

# pnpm version comes from "packageManager" in package.json
COPY --chown=node:node package.json pnpm-lock.yaml ./
RUN corepack install
RUN --mount=type=cache,id=pnpm-store,target=/home/node/.cache/pnpm-store,uid=1000,gid=1000 \
    pnpm config set store-dir /home/node/.cache/pnpm-store \
    && pnpm install --frozen-lockfile


# ---------------------------------------------------------------- dev
FROM base AS dev
COPY --chown=node:node . .
EXPOSE 5173
CMD ["pnpm", "dev"]


# ---------------------------------------------------------------- build
FROM base AS build
COPY --chown=node:node . .
ARG VITE_API_BASE_URL=http://localhost:8000
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
RUN pnpm build
