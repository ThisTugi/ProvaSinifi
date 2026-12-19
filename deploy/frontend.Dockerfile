# syntax=docker/dockerfile:1
# Frontend imajı (React + Vite). Yapı bağlamı: ./frontend (docker-compose.yml)
# 1) Node ile derle, 2) çıktıyı (dist/) küçük bir Nginx ile sun.

FROM node:22-alpine AS derle
WORKDIR /src
COPY package*.json ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=derle /src/dist /usr/share/nginx/html
# Tek sayfa uygulama: bilinmeyen yollar index.html'e düşer. /api ana Nginx'te ayrılır.
COPY <<'EOF' /etc/nginx/conf.d/default.conf
server {
    listen 80;
    server_tokens off;
    root /usr/share/nginx/html;

    location /assets/ {
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    # PDF.js worker'ı .mjs; nginx'in mime.types'ında mjs yoksa application/octet-stream
    # gider ve tarayıcı modülü reddeder ("Failed to fetch dynamically imported module").
    location ~* \.mjs$ {
        types { }
        default_type application/javascript;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
EOF
