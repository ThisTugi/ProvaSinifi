# Backend imajı. Yapı bağlamı: ./backend (docker-compose.yml)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /srv

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
# Elle çalıştırılan betikler (ör. Karşıt testi): docker compose exec backend python -m scripts.karsit_testi
COPY scripts ./scripts

# Root olarak çalışmasın.
RUN useradd --system --no-create-home prova
USER prova

EXPOSE 8000

# Backend'e yalnız Nginx iç ağdan ulaşır; gerçek istemci IP'si X-Forwarded-For'dan okunur.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
