# backend

FastAPI. Ayarlar repo kökündeki `.env` dosyasından okunur (`.env.example`'a bakın).

```
cd backend
py -3 -m venv .venv
.venv\Scripts\activate        # Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Kontrol: `GET http://localhost:8000/api/health`

Kütüphaneler: FastAPI, Uvicorn, pydantic-settings.
