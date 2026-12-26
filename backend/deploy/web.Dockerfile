FROM node:24-bookworm-slim AS build
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci --ignore-scripts=false
COPY frontend/ ./
ENV VITE_API_BASE_URL=/api/v1
ENV VITE_API_MODE=live
RUN npm run build
FROM nginx:stable-alpine
COPY backend/deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/dist/ /usr/share/nginx/html/
EXPOSE 8080
