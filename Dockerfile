FROM node:26.15.1-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214 AS base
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
