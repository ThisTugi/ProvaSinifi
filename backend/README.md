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

## LLM istemcisi (`app/llm.py`)

OpenAI uyumlu Chat Completions (`{LLM_BASE_URL}/chat/completions`). Sağlayıcı değişirse yalnız `.env` değişir.

- `MAX_PARALEL_CAGRI`: süreç genelinde aynı anda en çok bu kadar çağrı.
- 429 / 5xx / ağ hatası: `Retry-After`'a uyarak ya da üstel beklemeyle en çok 5 deneme. 400/401/403 tekrar denenmez.
- `json_cagir(sistem, kullanici, Sema)`: JSON ister, pydantic şemasıyla doğrular; geçersizse hatayı modele söyleyip bir kez yeniden dener.
- `sohbet(mesajlar, araclar=...)`: ham çağrı, araç (tool) tanımlarıyla; Başöğretmen döngüsü için.
- Sağlayıcı `response_format: json_object` desteklemiyorsa `.env`'de `LLM_JSON_MODU=false`.

Testler (ağ yok, sahte sağlayıcı): `pip install -r requirements-dev.txt` ve `python -m pytest -q tests`
