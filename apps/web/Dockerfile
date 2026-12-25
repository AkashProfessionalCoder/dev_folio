# Devfolio builder image: the React app served by nginx, with /api proxied to the API.
# Build from the repository root:
#   docker build -f apps/web/Dockerfile -t devfolio-web .
#   docker run -p 8080:8080 -e API_UPSTREAM=http://api:8000 devfolio-web
FROM node:22-alpine AS build
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/web/ ./
# Optional: a self-hosted Sandpack bundler for previews (see docs/architecture.md).
ARG VITE_SANDPACK_BUNDLER_URL=""
ENV VITE_SANDPACK_BUNDLER_URL=$VITE_SANDPACK_BUNDLER_URL
RUN npm run build

FROM nginx:1.27-alpine
ENV API_UPSTREAM=http://api:8000
COPY apps/web/deploy/default.conf.template /etc/nginx/templates/default.conf.template
COPY apps/web/deploy/devfolio-headers.conf /etc/nginx/snippets/devfolio-headers.conf
COPY --from=build /web/dist /usr/share/nginx/html
# The image's entrypoint renders the template with API_UPSTREAM, then starts nginx.
EXPOSE 8080
