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

Gerçek sağlayıcı duman testi (3 kısa çağrı; `.env` gerekli): `python -m scripts.llm_deneme`

## Alt agent'lar (`app/ajanlar/`)

- `kayit.py`: avcı kaydı `AVCILAR` (Zeki, Karsit, Mal). Yeni avcı = tek girdi. `avcilari_calistir(soru, llm, avcilar=[...])` seçilenleri paralel çalıştırır.
- `zeki.py`: çözer, `hesapla` aracını tool-calling ile kullanır; cevap ≠ anahtar → `yanlis_anahtar`.
- `karsit.py`: anahtarı görür, ikinci savunulabilir şıkkı ve belirsizliği arar → `iki_cevapli` / `belirsiz` / `yanlis_anahtar`.
- `mal.py`: önce kod sezgileri (en uzun şık, kökle kelime örtüşmesi, hepsi/hiçbiri, kesin ifade, yakınsama); net değilse ucuz LLM. Rastgele yok. Doğru bulursa → `ipucu_veriyor`.
- `sinif.py`: N öğrenci (4–20, varsayılan 10; %20 güçlü, %30 zayıf, kalan orta, uçlarda en az 2), her biri tüm sınavı tek çağrıda çözer; her öğrenciye farklı çalışma alışkanlığı, sıcaklık 0.9.
- `app/hesapla.py`: güvenli sympy hesaplayıcı. `eval`/`exec`/`sympify` yok; ifade `ast` ile ayrıştırılıp izinli düğümler sympy'ye çevrilir; büyük üs/faktöriyel reddedilir.

Agent'lar `yayinci` geri çağrısına API.md'deki `ogrenci_cevapladi` ve `hata` olaylarını gönderir (SSE adımı bunu bağlayacak).

`.env` seçenekleri: `LLM_SICAKLIK=false` (temperature kabul etmeyen modeller), `LLM_JSON_MODU=false`.
