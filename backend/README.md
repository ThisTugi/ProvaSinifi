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
Anahtarın eriştiği modeller ve hangisinin görsel okuduğu: `python -m scripts.llm_deneme --modeller` (önce `/models`, yoksa bilinen GLM adayları; aday başına 1 metin + 1 küçük görsel çağrısı). Belirli modeller: `--aday glm-4.7,glm-4.5v`.

`LLM_BASE_URL` zorunlu, varsayılanı yok: boşsa hiçbir çağrı yapılmaz (anahtar yanlış sağlayıcıya gitmesin). Yalnız `https://`.

Karşıt testi (HANDOFF "İlk test"; gerçek Zeki + Karşıt, 3 soru × 3 tekrar ≈ 18 çağrı): `python -m scripts.karsit_testi`
Kendi sorularınızla: `--dosya sorular.json` (`{"iki_cevapli": Soru, "yanlis_anahtar": Soru, "temiz": Soru}`), tekrar sayısı `--tekrar 4`.
Sonuç: `FİKİR KESİN` (çıkış 0), `B PLANI düşünülmeli` (1), `KARAR VERİLEMEDİ` (3, API hatası). Ölçüt: iki cevaplı ve yanlış anahtarlı soru ≥ 2/3 yakalanır, temiz soruda ≤ 1/3 yanlış alarm.

## Alt agent'lar (`app/ajanlar/`)

- `kayit.py`: avcı kaydı `AVCILAR` (Zeki, Karsit, Mal). Yeni avcı = tek girdi. `avcilari_calistir(soru, llm, avcilar=[...])` seçilenleri paralel çalıştırır.
- `zeki.py`: çözer, `hesapla` aracını tool-calling ile kullanır; cevap ≠ anahtar → `yanlis_anahtar`.
- `karsit.py`: anahtarı görür, ikinci savunulabilir şıkkı ve belirsizliği arar → `iki_cevapli` / `belirsiz` / `yanlis_anahtar`.
- `mal.py`: önce kod sezgileri (en uzun şık, kökle kelime örtüşmesi, hepsi/hiçbiri, kesin ifade, yakınsama); net değilse ucuz LLM. Rastgele yok. Doğru bulursa → `ipucu_veriyor`.
- `sinif.py`: N öğrenci (4–20, varsayılan 10; %20 güçlü, %30 zayıf, kalan orta, uçlarda en az 2), her biri tüm sınavı tek çağrıda çözer; her öğrenciye farklı çalışma alışkanlığı, sıcaklık 0.9.
- `app/hesapla.py`: güvenli sympy hesaplayıcı. `eval`/`exec`/`sympify` yok; ifade `ast` ile ayrıştırılıp izinli düğümler sympy'ye çevrilir; büyük üs/faktöriyel reddedilir.

Agent'lar `yayinci` geri çağrısına API.md'deki `ogrenci_cevapladi` ve `hata` olaylarını gönderir (SSE adımı bunu bağlayacak).

`.env` seçenekleri: `LLM_SICAKLIK=false` (temperature kabul etmeyen modeller), `LLM_JSON_MODU=false`.

**Rol başına sağlayıcı (isteğe bağlı):** `LLM_UCUZ_BASE_URL` + `LLM_UCUZ_API_KEY` ikisi de doluysa ucuz roller (Sınıf, Mal) o sağlayıcıya gider; güçlü roller (Başöğretmen, Zeki, Karşıt) ana sağlayıcıda kalır. Biri boşsa her şey ana sağlayıcıya gider; ana anahtar hiçbir zaman ikinci adrese gönderilmez. Her sağlayıcının ayrı paralel sınırı var (`MAX_PARALEL_CAGRI` her biri için). `LLM_UCUZ_JSON_MODU` boşsa `LLM_JSON_MODU`'nu izler. `/api/health` → `ucuz_ayri_saglayici`. Tek sağlayıcıya dönmek: `LLM_UCUZ_*` satırlarını sil, kod değişmez.

## İstatistik (`app/istatistik.py`, tamamen kod)

Puan = doğru/soru × 100 (boş = yanlış, hata alan öğrenci hariç); ortalama + %95 t-aralığı; geçme oranı; soru zorluğu p; D = p(güçlü) − p(zayıf); şık ve güçlü dağılımı. Sinyaller: `negatif_ayirt_edicilik` (D < 0), `olu_celdirici`, güçlülerin ≥ %50'si aynı yanlış şıkta → `iki_cevapli`.

## Başöğretmen (`app/basogretmen.py`, karma yapı)

1. **Tarama (kod):** her soruya avcılar paralel + sınıf → istatistik → `istatistik` olayı (tur 1).
2. **Döngü (LLM, tool-calling):** araçlar `isaretle`, `saglam_say`, `soruyu_duzelt`, `tekrar_test_et`, `hesapla`, `bitir`. Her çağrı `karar` olayı.
   Kod sınırları: yalnız işaretli soru düzeltilir; soru başına en çok 2 düzeltme; düzeltmeden sonra test zorunlu; kararsız soru varken `bitir` kabul edilmez; en çok 16 LLM turu.
3. **Kapanış (kod):** karar verilmeyen soru bulgusu varsa şüpheli, yoksa sağlam; test edilmemiş düzeltme otomatik test edilir. LLM çökerse de rapor üretilir.
4. **Rapor:** API.md'deki biçim; düzeltme varsa tur 2 istatistiği (düzeltilen soruda tekrar test cevaplarıyla).

`Basogretmen(sinav_id, sorular, llm, yayinci, mevcut=10, avcilar=None, hedef_ortalama=None).calistir() -> Rapor`

## Uç noktalar ve SSE (`app/api.py`, `app/depo.py`)

API.md'deki tüm uç noktalar. Canlı akış bellek içi depoda; `DATABASE_URL` doluysa sınavlar ve biten çalışmalar (olaylar + rapor) PostgreSQL'e de yazılır (`app/kalici.py`, tablolar açılışta kurulur), bellekte olmayan kayıt veritabanından yüklenir. Bağlantı kurulamazsa bellek içi devam eder; `/api/health` → `veritabani`. `/calistir` arka planda Başöğretmen'i başlatır; olaylar çalışmanın günlüğüne yazılır, `/akis` baştan (ya da `Last-Event-ID`'den) oynatır ve 15 sn'de bir `: canli` gönderir. LLM ayarlı değilse 503, aynı anda `ES_ZAMANLI_CALISMA` (varsayılan 2) çalışma varsa 429. Sınıftan hiç öğrenci cevap veremezse çalışma `hata` (`son: true`) ile biter, sıfırlı rapor üretilmez.

Demo sınavı `app/veri/ornek_sinav.json` (yanlış anahtarlı, iki cevaplı, ipucu veren ve temiz sorular); `.env`'de `ORNEK_SINAV_YOLU` ile değiştirilebilir.

## Kayıt ve tekrar oynatma (`app/kayitlar.py`)

Gerçek çalışma kaydı: `python -m scripts.kaydet --ad demo --mevcut 10` → `app/veri/kayitlar/demo.json` (olaylar zaman damgalı + rapor; repoya girer). `.env`'de `OTOMATIK_KAYIT_ADI=son` ise API'den başlatılan her başarılı çalışma da kaydedilir. Oynatma: `POST /api/kayitlar/{ad}/oynat?hiz=2`, LLM çağrısı yok, kota harcamaz; `basladi` ve raporda `tekrar_oynatma: true`. Klasör: `KAYIT_KLASORU`.
