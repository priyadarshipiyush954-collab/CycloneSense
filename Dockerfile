FROM node:24.20.0-bookworm-slim@sha256:ba849c60be29959425b8734d57b8b4b7d56f98edd9504c9af091d5281095a71e AS base
WORKDIR /app
COPY package.json package-lock.json ./
ARG RELEASE_SHA
ENV RELEASE_SHA=$RELEASE_SHA

FROM base AS build
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY index.html server.ts tsconfig.json vite.config.ts ./
COPY server/ server/
COPY shared/ shared/
COPY src/ src/
COPY public/ public/
RUN npm run build

FROM base
ENV NODE_ENV=production PORT=3000
RUN npm ci --omit=dev --ignore-scripts --no-audit --no-fund --cache=/tmp/npm && rm -rf /tmp/npm
COPY --from=build /app/dist ./dist
USER node
EXPOSE 3000
HEALTHCHECK --interval=15s --timeout=5s CMD ["node", "-e", "fetch('http://127.0.0.1:3000/ready').then(r=>process.exit(r.ok?0:1))"]
CMD ["node", "dist/server.cjs"]
