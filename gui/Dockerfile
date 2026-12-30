FROM node:22-slim AS build
WORKDIR /app
COPY package.json yarn.lock ./
RUN yarn install --frozen-lockfile --ignore-scripts --network-timeout 100000
COPY . .
RUN yarn generate

FROM caddy:2-alpine
COPY Caddyfile Caddyfile.proxy site.caddy /etc/caddy/
COPY --from=build /app/.output/public /srv
