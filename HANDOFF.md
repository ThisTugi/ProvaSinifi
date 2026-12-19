# HANDOFF: Prova Sınıfı

GDG On Campus Yaşar Üniversitesi Agentic Hackathon, 2026-12-19. Tema eğitim. Repo: https://github.com/ThisTugi/ProvaSinifi (19:00'da public olmalı). Canlı adres: `https://group11.gdgoncampusyu.com` (takım 11).

## Tek cümle

Sınavınızı öğrencilerden önce kişilikli yapay bir sınıf çözsün; hatalı soruyu sınavdan sonra değil, önce bulun.

## Sorun

Hatalı, iki cevaplı, ipucu veren ya da belirsiz sınav soruları ancak öğrenciler çözdükten sonra fark ediliyor (iptal, itiraz, haksız not). Soruları önceden gerçek öğrencilerle denemek pahalı ve yavaş. Akademide "LLM ile simüle öğrenci" çalışmaları var (Generative Students 2024, QG-SMS 2025, Gorgun 2026), ama hocanın kullanabileceği hazır bir ürün bulunamadı.

## Çözüm ve kapsam

- Hoca çoktan seçmeli sınavı ve cevap anahtarını girer (form ya da sabit metin biçimi; PDF ilk sürümde yok).
- İki katman çalışır:
  - **Hata avcıları** (kişilikli, her biri ayrı bir hata türü avlar).
  - **Sınıf simülasyonu** (seviyelere dağılmış 10 sıradan öğrenci; istatistik için).
- Kod istatistik hesaplar, Başöğretmen şüpheli soruları seçer, düzeltir, yeniden test eder (en çok 2 tur).
- Çıktı: soru soru sağlık raporu, tahmini ortalama (önce/sonra, aralıkla), düzeltilmiş sınav.
- **Kapsam dışı:** açık uçlu sorular, PDF okuma, giriş ekranı, konu bazlı analiz, gerçek sonuçlarla kıyas (sunumda "sonraki adım"). 16:35 kararı: klasik soru bugün eklenmiyor, yol haritasında (`SUNUM.md`, README).

## Agent'lar

| Ad | Tür | Ne yapar | Yakaladığı hata | Model |
|---|---|---|---|---|
| **Başöğretmen** | Ana agent (tool-calling) | Araçları çağırır, şüpheli soruları seçer, düzeltir, tekrar test eder | Döngüyü yönetir | Güçlü |
| **Zeki** | Alt agent | Çözer, `hesapla` ile doğrular | Yanlış cevap anahtarı | Güçlü |
| **Karşıt** | Alt agent | Çözmez; "başka bir şık da savunulabilir mi?" diye ikinci doğruyu arar | İki cevaplı / belirsiz soru | Güçlü |
| **Mal** | Yarı kod, yarı LLM | Konuyu bilmez, yüzeysel ipucuyla tahmin eder (en uzun şık, sorudaki kelimeyi tekrarlayan şık, "hepsi/hiçbiri"). Rastgele tahmin etmez. | Cevabı ele veren soru | Ucuz |
| **Acele** (zaman kalırsa) | Alt agent | Soruyu yarım okur | Gözden kaçan "değildir" gibi tuzaklar | Ucuz |
| **Sınıf** | Tek şablon × 10 çalıştırma | Seviyeye göre (2 güçlü, 5 orta, 3 zayıf) tüm sınavı tek çağrıda çözer | Ortalama, zorluk, ayırt edicilik verisi | Ucuz |

Jüriye dürüst sayı: 1 ana agent + 5 alt agent; istatistik düz kod.

## Başöğretmen araçları

- `avcilari_calistir(soru_id)`: Zeki, Karşıt, Mal paralel.
- `sinifi_calistir(sinav_id)`: 10 öğrenci, her biri tek çağrı.
- `istatistik_hesapla(sinav_id)`: kod; ortalama, dağılım, soru zorluğu p, ayırt edicilik D = p(güçlü) − p(zayıf), çeldirici seçilme oranı.
- `hesapla(ifade)`: sympy, `eval` yok.
- `soruyu_duzelt(soru_id, sorun)`: yalnız işaretli sorular.
- `tekrar_test_et(soru_id)`: düzeltilen soruyu avcılara ve sınıfa yeniden çözdürür.

## Şüpheli soru sinyalleri

- Zeki'nin cevabı ≠ anahtar → anahtar hatalı olabilir.
- Karşıt ikinci bir savunulabilir şık buldu / güçlü öğrenciler iki şıkka bölündü → iki cevaplı/belirsiz.
- Mal doğru yaptı → ipucu veriyor.
- D < 0 (zayıflar güçlülerden çok doğru) → soru hatalı.
- Hiç seçilmeyen şık → ölü çeldirici (bilgi amaçlı).

## Teknoloji (öneri; sağlayıcı belli olunca kesinleşir)

- Backend: Python + FastAPI, sponsor LLM SDK'sı. Canlı akış SSE.
- Frontend: React (Vite).
- Veritabanı: PostgreSQL.
- Deploy: VM'de Docker Compose + Nginx. SSE için `proxy_buffering off;` ve yüksek `proxy_read_timeout`.
- LLM: sponsor Learnrithm anahtarı, **sağlayıcı ve model: doldurulacak**.

## Riskler ve önlemler

- **Aynı modelin kopyaları aynı hatayı yapar** (anlaşmazlık çıkmaz): Karşıt'ın görevi açıkça "ikinci doğruyu bul". Önce 15 dk test (aşağıda).
- **API limiti (429):** aynı anda en çok 4–5 çağrı, hata alınca bekleyip tekrar.
- **Bozuk JSON:** yapılandırılmış çıktı/araç şeması, doğrula, bir kez yeniden dene.
- **Süre:** tam çalıştırma 30–60 sn; SSE şart, demo sınavı 5–6 soru.
- **Her çalıştırmada farklı sonuç:** demo soruları 3–4 kez çalıştırılıp tutarlı yakalandığı doğrulanır.
- **Sağlam soruyu bozmak:** yalnız işaretli soru düzeltilir, en çok 2 tur.
- **Ortalama tahmini kaba:** "tahmini" ve aralıkla sunulur; asıl değer önce/sonra karşılaştırması.
- **Anahtar sızması:** `.env` ilk commit'ten önce `.gitignore`'da.
- **B planı:** Karşıt testi geçmezse "Öğretmen Sensin" (öğrenci 4 agent'lı yapay sınıfa konu anlatır); aynı agent iskeleti.

## İlk test (13:00'a kadar, Kişi 3)

Üç soru yaz: (1) bilerek iki cevaplı, (2) bilerek yanlış anahtarlı, (3) temiz. Zeki ve Karşıt prompt'larıyla 3'er kez çalıştır. 1 ve 2 yakalanıp 3 temiz geçerse fikir kesinleşir.

## Durum

_Her anlamlı adımdan sonra güncelle: tarih-saat · kim · ne bitti · ne yarım · sıradaki adım._

- 2026-12-19 12:25 · kurulum · Repo iskeleti: CLAUDE.md, HANDOFF.md, GOREVLER.md, API.md, .gitignore, .env.example. Kod yok. **Sıradaki:** LLM sağlayıcısını öğren; Kişi 3 sunucu + Karşıt testi, Kişi 1 backend iskeleti, Kişi 2 frontend iskeleti (mock verilerle).
- 2026-12-19 12:33 · Kişi 1 · Backend adım 1: `backend/` FastAPI iskeleti, `GET /api/health` (anahtarı değil yalnız `llm_ayarli` döner), ayarlar repo kökündeki `.env`'den (pydantic-settings), CORS `CORS_ORIGINS` ile. PostgreSQL bağlantısı henüz yok. **Sıradaki:** LLM istemcisi (paralel sınır, 429 tekrar, JSON doğrulama).
- 2026-12-19 12:39 · Kişi 1 · Backend adım 2: `backend/app/llm.py` LLM istemcisi (OpenAI uyumlu Chat Completions; `MAX_PARALEL_CAGRI` sınırı, 429/5xx'te Retry-After/üstel bekle-tekrar, JSON ayrıştırma + pydantic doğrulama + bir kez yeniden deneme, araç çağrısı desteği), 9 birim testi geçiyor (sahte sağlayıcı). `.env.example`'a `LLM_BASE_URL` eklendi. Gerçek sağlayıcıyla henüz denenmedi. **Sıradaki:** alt agent'lar (Zeki + sympy `hesapla`, Karşıt, Mal, Sınıf).
- 2026-12-19 12:47 · Kişi 3 · Deploy adım 1: `docker-compose.yml` (db=PostgreSQL 16, backend, frontend, nginx; dışarı yalnız 80/443), `deploy/` altında backend/frontend Dockerfile'ları (backend/ ve frontend/ klasörlerine dokunmadan), Nginx (`/`→frontend, `/api/`→backend, SSE için `proxy_buffering off` + `proxy_read_timeout 300s`; frontend yokken yer tutucu sayfa), HTTPS ayarı ve `deploy/KURULUM.md`. Nginx yerelde sahte SSE ile sınandı; Docker yığını henüz sunucuda çalıştırılmadı. Sunucu `.env`'ine `POSTGRES_PASSWORD` ve `CORS_ORIGINS` eklenmeli (KURULUM.md). Frontend için `npm run build` → `dist/` varsayıldı. **Sıradaki:** sunucuda boş iskeleti ayağa kaldır; Karşıt testi betiği.
- 2026-12-19 12:51 · Kişi 1 · Backend adım 3: alt agent'lar `backend/app/ajanlar/` (Zeki tool-calling + sympy `hesapla`, Karşıt, Mal kod sezgisi + ucuz LLM, Sınıf 4–20 öğrenci, varsayılan 10) ve avcı kaydı (Başöğretmen hangi avcının çalışacağını seçebilir). Güvenli `hesapla` (`ast` → sympy, eval yok). 42 test geçiyor (sahte sağlayıcı). **Gerçek API ile henüz denenmedi** (`.env` yok; `python -m scripts.llm_deneme` hazır). Acele yok (kayda tek girdiyle eklenir). **Sıradaki:** Başöğretmen döngüsü. API.md'ye `/calistir` için isteğe bağlı `sinif_mevcudu` ve `avcilar` alanları 6. adımda eklenecek (Kişi 2'ye duyurulacak).
- 2026-12-19 13:03 · Kişi 1 · Backend adım 4 + 5: `backend/app/istatistik.py` (kod: ortalama + %95 aralık, p, D, şık dağılımı, sinyaller) ve `backend/app/basogretmen.py` karma döngü: tarama kodda sabit; Başöğretmen `isaretle` / `saglam_say` / `soruyu_duzelt` / `tekrar_test_et` / `hesapla` / `bitir` araçlarıyla karar verir, her adım `karar` olayı. Kod sınırları: yalnız işaretli soru, en çok 2 düzeltme, düzeltme sonrası test zorunlu, LLM çökerse kuralla kapanış ve rapor yine üretilir. 49 test geçiyor (sahte sağlayıcı). **Gerçek API ile henüz denenmedi.** İstatistik birim testleri `backend/tests/test_istatistik.py` içinde (Kişi 3'ün `tests/` görevi için hazır). **Sıradaki:** uç noktalar + SSE (adım 6), API.md'ye `/calistir` için `sinif_mevcudu` ve `avcilar`.
- 2026-12-19 13:19 · Kişi 1 · Backend adım 6: API.md'deki tüm uç noktalar + SSE (`backend/app/api.py`, bellek içi depo `depo.py`; Last-Event-ID ile yeniden bağlanma, 15 sn canlı tutma, LLM yoksa 503, aynı anda 2 çalışma sınırı → 429). API.md güncellendi: `/calistir` için isteğe bağlı `sinif_mevcudu` (4–20) ve `avcilar`; `hata` olayında `son`; `basladi` olayında `sorular`. Demo sınavı `backend/app/veri/ornek_sinav.json` (Kişi 3 kendi demo sınavını buraya koyabilir ya da `ORNEK_SINAV_YOLU`). 56 test geçiyor. PostgreSQL bağlı değil (yeniden başlatmada sınavlar gider). **Gerçek API ile henüz denenmedi** (sağlayıcı şu an kapalı). **Sıradaki:** API açılınca `python -m scripts.llm_deneme` + demo sınavını uçtan uca çalıştır; 15:00 frontend entegrasyonu.
- 2026-12-19 13:23 · Kişi 1 · Karşıt testi betiği hazır (Kişi 3 için): `cd backend` → `python -m scripts.karsit_testi` (gerçek Zeki + Karşıt; iki cevaplı / yanlış anahtarlı / temiz soru × 3 tekrar ≈ 18 çağrı, ~1 dk). Çıktı `FİKİR KESİN` ya da `B PLANI düşünülmeli`. Kendi sorularınız için `--dosya` (biçim `backend/README.md`). Sahte sağlayıcıyla doğrulandı (61 test); gerçek API kapalı olduğu için henüz çalıştırılmadı. **Sıradaki:** API açılınca önce `python -m scripts.llm_deneme`, sonra bu betik.
- 2026-12-19 13:25 · Kişi 3 · **Boş iskelet canlıda:** `https://group11.gdgoncampusyu.com` (HTTP→HTTPS, `/api/health` ok, `/` yer tutucu sayfa). Sunucuda hazır gelen nginx + Certbot sertifikası önde kalıyor (`deploy/sunucu-nginx.conf`), Docker yığını `127.0.0.1:8080` arkasında; repo `/opt/ProvaSinifi` (salt okunur deploy key). Güncelleme: `git pull && docker compose up -d --build`. LLM anahtarı `.env`'de henüz yok. **Uyarı:** kampüs ağı alan adını DNS'te (5.5.5.5) ve güvenlik duvarında engelleyebiliyor; demo/jüri için mobil veri yedeği. **Sıradaki:** frontend gelince `docker compose up -d --build`; Karşıt testi anahtar bekliyor.
- 2026-12-19 13:32 · Kişi 2 · Giriş, yerel metin PDF aktarımı, elle giriş, örnek sınav bağlantısı, 4–20 kişilik animasyonlu sınıf ve karar paneli hazır. Mobil ve masaüstü elle giriş testi geçti. Sırada gerçek SSE entegrasyon testi ve ayrıntılı rapor var.
- 2026-12-19 13:32 · Kişi 1 · **`LLM_BASE_URL` artık zorunlu** (varsayılan adres kaldırıldı; boşsa backend hiçbir LLM çağrısı yapmaz, `/calistir` 503). Sunucu `.env`'ine de yazılmalı: Z.ai GLM için `https://api.z.ai/api/coding/paas/v4`. Model yoklama: `python -m scripts.llm_deneme --modeller` (hangi modeller açık, hangisi görsel okuyor). 64 test. **Sıradaki:** API açılınca yoklama → model adlarını `.env`'e yaz → `llm_deneme` → `karsit_testi`.
- 2026-12-19 13:36 · Kişi 1 · Sponsor anahtarı denendi: anahtar geçerli, `/models` 13 model veriyor (glm-4.5, glm-4.5-air, glm-4.6, glm-4.7, glm-5, glm-5-turbo, glm-5.1–5.4, glm-5.3-flash/flashx). Ama her sohbet çağrısı **HTTP 429, kod 1113: "Insufficient balance or no resource package"**, yani hesapta bakiye/paket yok; organizatör açmalı. Backend artık bu hatada boşuna tekrar denemiyor. Görsel desteği henüz ölçülemedi. **Sıradaki:** organizatör paketi açınca `python -m scripts.llm_deneme --modeller`.
- 2026-12-19 13:54 · Kişi 2 · Piksel öğretmen masası giriş ekranı ve /#sinif örnek sınıf önizlemesi eklendi. 375 ve 1366 px testleri geçti. Canlı konuşmalar sağlayıcı erişimi bekliyor.
- 2026-12-19 14:03 · Kişi 2 · Üstten 2B sınıf, konuşanlar tahtası, SSE seviyeleri ve ilk tur grup/birey sonuçları eklendi. İki birim testi ve mobil/masaüstü kontrolleri geçti. Canlı sağlayıcı testi bekliyor.
- 2026-12-19 14:05 · Kişi 1 · **Rol başına sağlayıcı:** sponsor paketi açılana kadar ücretsiz kurulum için `.env`'e isteğe bağlı `LLM_UCUZ_BASE_URL` + `LLM_UCUZ_API_KEY` (+ `LLM_UCUZ_JSON_MODU`) eklendi. Doluysa Sınıf ve Mal bu sağlayıcıya, Başöğretmen/Zeki/Karşıt ana sağlayıcıya gider; boşsa her şey ana sağlayıcıda (eski davranış). Plan: ana = Groq `openai/gpt-oss-120b` (ücretsiz: 10 RPM, 100 istek/gün, 8K TPM), ucuz = Gemini Flash (ücretsiz). Kota dar: geliştirmede 3–4 soruluk sınav ve `sinif_mevcudu=4`. Sponsor gelince `LLM_*` sponsor değerleri, `LLM_UCUZ_*` silinir; kod değişmez. 69 test. Gerçek Groq/Gemini ile henüz denenmedi. **Sıradaki:** anahtarlar `.env`'e → `python -m scripts.llm_deneme` → `karsit_testi`.
- 2026-12-19 14:11 · Kişi 2 · Animasyonlu boş sınıf, öğrencilerin giriş ve oturma hareketleri, sınavdan önce seviyeye göre kısa sahne replikleri eklendi. Replikler SSE ve puanlardan bağımsız. Derleme ve tarayıcı testleri geçti. Canlı sağlayıcı testi bekliyor.
- 2026-12-19 14:17 · Kişi 2 · Ana ekran pencereleri ve eşyaları yenilendi, öğretmen etiketi girişten kaldırıldı. Yöntem ekranında PDF ve elle giriş kaldı. Yürüyen ve oturan öğrenci aynı çizimi kullanıyor. 375 ve 1366 px testleri geçti.
- 2026-12-19 14:22 · Kişi 1 · **Gerçek API ile ilk uçtan uca çalışma geçti** (ana Groq `openai/gpt-oss-120b`, ucuz Gemini `gemini-3.5-flash-lite`). `llm_deneme` 3/3 OK; iki model de JSON modu ve araç çağırmayı destekliyor. `gemma-4-31b-it` kullanılamaz (84 sn, JSON yerine düşünce metni, 503). Demo sınavı (6 soru, 4 öğrenci): ~6,3 dk; 1. sorunun anahtar hatası bulundu (B→C), 2. sorunun iki doğrusu (Yunus/Yarasa) bulundu; 3–6 sağlam; sonra temiz tekrar test. Gözlemler: (1) çok sayıda 429 (Groq 8K TPM) → yavaş; (2) Başöğretmen 2. soruyu ilk düzeltmede yine memeliyle (Köpek) değiştirdi, tekrar testten sonra ikinci düzeltmeyle oturdu; (3) Mal yanlış anahtara (B) denk gelince `ipucu_veriyor` diyor, anahtar hatalı soruda yanlış alarm. **Kota riski:** bir çalışma ~30 Groq isteği; Groq ücretsiz günde 100 istek, 14:22.de 59 kaldı ve sıfırlanma teslimden sonra. Demo için en çok 1–2 canlı çalışma kaldı. **Sıradaki:** Zeki/Karşıt'ı Gemini'ye almak ya da başarılı bir çalışmanın SSE olaylarını kaydedip demoda tekrar oynatmak (karar bekliyor).
- 2026-12-19 14:22 · Kişi 2 · Ana ekran ve sınıfta pencere yerine çapraz gün ışığı eklendi. Kapı girişlerle eşzamanlı açılıp kapanıyor. 375 ve 1366 px tarayıcı testleri ve derleme geçti.
- 2026-12-19 14:29 · Kişi 2 · Giriş düğmesi büyütüldü, mevcut seçimi tahta temasına geçti, konuşanlar bölümünde üç isim ve aktif konuşmacı vurgusu var. Mobil ve masaüstünde kontrol edildi.
- 2026-12-19 14:34 · Kişi 2 · Elle giriş ve kontrol ekranı kaldırıldı. PDF anahtarı okunuyor, eksikler mevcut seçiminde tamamlanıyor. Konuşanlar yalnız Temel grubundan. İki PDF senaryosu mobil ve masaüstünde geçti.
- 2026-12-19 14:36 · Kişi 2 · Sınavı Yükle ana ekrandan doğrudan PDF seçiyor. Konuşanlar alanında yalnız bir Temel öğrencisi var. Mobil ve masaüstü PDF akışları geçti.
- 2026-12-19 14:39 · Kişi 1 · **Demo kaydı hazır, LLM'siz tekrar oynatma** (af97cbf, 7cc5be0). Frontend için: `POST /api/kayitlar/demo/oynat?hiz=1` → `{sinav_id, calisma_id}`, sonra normal `/akis` + `/rapor` (API.md). `basladi` ve raporda `tekrar_oynatma: true` → "Kayıttan" rozeti göster. Kayıt: 6 soru, 10 öğrenci, güçlü `qwen/qwen3.8-27b` (Groq) + ucuz Gemini 3.5 Flash Lite; 1. soru anahtar hatası (B→C) ve 2. soru iki doğru (Yunus/Yarasa→Kertenkele) bulunup düzeltildi; özet zengin. Oynatma ~2 dk (hiz=1). **Akışta 6 `hata` olayı var** (Zeki 5 soruda Groq 429, bir öğrenci 429): frontend bunları kırmızı çökme gibi değil, ilgili ajan kartında küçük "zaman aşımı" notu olarak göstermeli. Zeki son adım 400 hatası düzeltildi. Qwen Başöğretmen'de bir kez araç şemasına uymayan argüman verdi (400) → güçlü rol için gpt-oss-120b daha sağlam ama kotası bugün bitti. 72 test. **Sıradaki:** 15:00 entegrasyonu oynatmayla; temiz kayıt için 429 tekrar sayısını artırıp yarın/kota açılınca yeniden kaydetmek.
- 2026-12-19 14:42 · Kişi 2 · Ana sayfa altına Hakkında bölümü eklendi. Eski PDF ekranının stilleri temizlendi. Mobil ve masaüstünde doğrudan PDF → mevcut akışı doğrulandı.
- 2026-12-19 15:15 · Kişi 1 · **Organizatörün ortak Claude anahtarı çalışıyor.** `llm_deneme --modeller`: claude-sonnet-5-5 / haiku-5-5 / opus-5-5 erişimli, üçü de görsel okuyor; 3 çağrı (düz, JSON, araç) geçti. Ayar (Kişi 3: sunucu `.env`'sine de): `LLM_BASE_URL=https://api.anthropic.com/v1`, `LLM_API_KEY=<ortak anahtar>`, `LLM_MODEL_GUCLU=claude-sonnet-5-5`, `LLM_MODEL_UCUZ=claude-haiku-5-5`, **`LLM_JSON_MODU=false`** (Anthropic `json_object` kabul etmiyor, 400; şema prompt'ta, doğrulama kodda). Anahtar 13 takımla ortak: jüri turunda 429 olabilir, `MAX_PARALEL_CAGRI` düşük tutulsun, kayıttan oynatma yedek kalsın. Anahtar repoya asla girmez.
- 2026-12-19 15:23 · Kişi 3 · **Sunucu canlı LLM'e bağlandı, Karşıt testi geçti.** Sunucu `.env`: 15:15 satırındaki ayarlar + **`LLM_SICAKLIK=false`** (şart: Claude 5.5 modelleri `temperature` gönderilince her çağrıda 400 veriyor). Sunucuda `llm_deneme` 3/3 OK; `karsit_testi` (claude-sonnet-5-5, 3 tekrar, 18 sn): iki_cevapli 3/3, yanlis_anahtar 3/3, temiz soruda yanlış alarm 0/3 → **SONUÇ: FİKİR KESİN**. `/api/health` → `llm_ayarli: true`.
- 2026-12-19 15:28 · Kişi 3 · `ornek/` eklendi: demo sınavı tek kaynakta kalıyor (`backend/app/veri/ornek_sinav.json`), `ornek/beklenen.json` hangi soruda hangi hatanın bilerek olduğunu tutuyor, `ornek/demo_kontrol.py` siteyi N kez gerçek LLM ile çalıştırıp hataların yakalandığını sayıyor (`python3 ornek/demo_kontrol.py --adres http://127.0.0.1:8080`). Yerelde sahte LLM ile betik denendi; gerçek LLM ile sunucuda henüz çalıştırılmadı. Demo sınavı değişirse `beklenen.json` da güncellenmeli.
- 2026-12-19 15:28 · Kişi 1 · **Claude ile zor (YKS düzeyi) sınav testi: 6/6 doğru sınıflandırma, hata olayı yok, 82 sn.** Sınav `backend/app/veri/zor_sinav.json` (3 bilinçli hata: 2. log anahtarı C→B, 3. iki doğru 45/51, 5. permütasyon anahtarı A→C; 1, 4, 6 sağlam). Başöğretmen üç hatayı da buldu ve doğru düzeltti (3. sorunun D şıkkı 51→50), sağlam sorulara alarm vermedi; tekrar testler temiz. Mal 4. ve 6. soruda tesadüfen doğru bulup `ipucu_veriyor` dedi, Başöğretmen bunu şans diye eledi. Kayıt `kayitlar/zor.json`, oynatma `POST /api/kayitlar/zor/oynat` (hata olayı içermediği için jüri için `demo`'dan iyi). **Önemli:** Claude 5.5 OpenAI uyumlu uçta `temperature` 400 veriyordu, tüm çalışmalar çöküyordu; ec39a79 ile istemci bunu kendisi tanıyıp temperature'sız tekrarlıyor. Sunucuda `git pull && docker compose up -d --build` gerekli.
- 2026-12-19 15:36 · Kişi 3 · **Güvenlik (adım 4).** Repo geçmişi tarandı (`git log -p --all`, anahtar/parola/özel anahtar kalıpları): sır yok, yalnız `.env.example` izleniyor. Docker Nginx'e eklendi (`deploy/nginx*.conf`): `/api/sinav/{id}/calistir` için IP başına hız sınırı (dakikada 6, ardışık 5 istek serbest, fazlası 429; gerçek IP ana Nginx'in `X-Real-IP` başlığından), açık gövde sınırı 1 MB (413). Yerel Nginx ile denendi: 8 istekte 5×200 + 3×429, başka IP ve diğer API yolları etkilenmiyor. CORS yalnız kendi alan adı (`.env` `CORS_ORIGINS`), canlıda doğrulandı. Sunucuda devreye almak için: `git pull && docker compose up -d --build && docker compose restart nginx`. Demo kontrolü sunucuda gerçek LLM ile geçti (1 tekrar, 4 öğrenci: 3 hata yakalandı, 0 yanlış alarm).
- 2026-12-19 15:45 · Kişi 3 · **`tests/` (adım 5):** istatistik için bağımsız 15 birim testi (`tests/test_istatistik_bilinen_degerler.py`): elle hesaplanmış 5 öğrenci × 4 soru örneğinde puanlar, ortalama 60,0, %95 aralık (18, 100), geçme oranı, soru başına p / D / şık dağılımı; ayrıca boş ve geçersiz cevap, hata alan öğrenci, negatif D, ölü çeldirici, tek öğrenci. 15/15 geçti (`python -m pytest tests`, backend sanal ortamıyla, repo kökünden). Hız sınırı canlıda doğrulandı (aynı anda 9 istek → 5 geçti, 4×429).
- 2026-12-19 15:40 · Kişi 1 · **Benzersiz öğrenciler ve kişilikler:** her öğrencinin `isim`, `kisilik` (8 tür; 2. öğrenci hep İtirazcı), `ayrinti` alanı var; seviye ne kadar bildiğini, kişilik nasıl düşünüp yanıldığını belirliyor. Öğrenciler `itiraz` yazabiliyor (`ogrenci_cevapladi.itiraz`); Başöğretmen itirazları sinyal olarak tartıyor (güçlü/çok kişinin gerekçeli itirazı ciddi, tek zayıf itirazcı değil). API.md güncellendi (yalnız ekleme). **Kişi 2:** kartta isim + kişilik, itirazı balon olarak göster. Claude ile zor sınav, 8 öğrenci: yine 6/6 doğru; itirazcı Mert 4. soruya da ifade itirazı yaptı, Başöğretmen sağlam bıraktı. Sınır: bariz hatada (3. soru) zayıf rolündeki Haiku da itiraz ediyor. Kayıt `zor2` (8 öğrenci, itirazlı; jüri için `zor`dan zengin). 75 test.
- 2026-12-19 16:55 · Kişi 1 · **PostgreSQL bağlandı** (`backend/app/kalici.py`, asyncpg). Sınav oluşturulunca, çalışma bitince (olaylar + rapor) yazılır; `sinavlar` ve `calismalar` tabloları açılışta kurulur. Bellekte olmayan sınav/çalışma veritabanından yüklenir (yeniden başlatmadan sonra rapor ve `/akis` kayıttan çalışır). Bağlantı yoksa ya da `DATABASE_URL` boşsa bellek içi devam (varsayılan artık boş; compose dolduruyor). `/api/health` → `veritabani: true/false`. 78 test (sahte veritabanıyla); **gerçek Postgres ile yalnız sunucuda denenecek.** **Kişi 3:** `git pull && docker compose up -d --build`, sonra `/api/health`'te `veritabani: true`; bir sınav çalıştır, `docker compose restart backend`, aynı `/api/calisma/{id}/rapor` hâlâ dönmeli.
- 2026-12-19 15:11 · Kişi 2 · codex/modern-akademik dalında giriş ve sınıf mevcudu ekranları yenilendi. PDF, seviye grafiği ve sınıfa geçiş mobil/masaüstünde sınandı. Canlı sınıf mevcut piksel görünümünü koruyor.
- 2026-12-19 15:14 · Kişi 2 · Modern akademik dalında hazırlıktan Sonuçları getir ile doğrudan analize geçiliyor. Ortalama, aralık, geçme oranı, dağılım ve soru kartları ekip kaydıyla test edildi. Yerel /api/health 500, canlı test bekliyor.
- 2026-12-19 15:19 · Kişi 2 · Akademik dalda seviye ağırlıkları ve ilk tur tahmini eklendi. Vite PROVA_API_TARGET ile ayarlanıyor. Yerel kayıtla proxy ve SSE testi geçti. Ekip adresi bu ağda 5.5.5.5, HTTPS zaman aşımı. Mobil veriyle canlı bağlantı doğrulanmalı.
- 2026-12-19 15:21 · Kişi 2 · Seviye düğmeleri yalnız seçilen grubu ve toplam mevcudu değiştiriyor. Raporda ilk analiz mevcudu korunuyor. Mobil ve masaüstü testleri geçti.
- 2026-12-19 15:24 · Kişi 2 · Seviye grafikleri bağımsız. Açık sekmede Orta 5→6, toplam 10→11, İleri ve Temel sabit doğrulandı.
- 2026-12-19 16:39 · Kişi 2 · Hakkında ve iletişim güncellendi. Sonuçlarda yalnız ilk yanıtlar hesaplanıyor. Sunucunun tekrar testi değişmedi. Kayıtlı sınav mobil ve masaüstünde 65/100 verdi.
- 2026-12-19 17:05 · Kişi 1 · **Kişi 2 için (demo için önemli):** `frontend/main.jsx:26` akışı ilk `istatistik` olayında kapatıyor ve yalnız `basladi`/`ogrenci_cevapladi` olaylarını kaydediyor. Bu yüzden Başöğretmen'in `karar`, `soru_durumu`, `duzeltildi` ve 2. tur sonucu ekrana gelmiyor; ürünün asıl farkı (hatalı soruyu bulup düzeltmesi) demoda görünmüyor. Öneri: istatistik yine ilk turdan hesaplansın ama akış `bitti` (ya da `son: true`) gelene kadar açık kalsın, `karar`/`soru_durumu`/`duzeltildi` de kaydedilsin (Room.jsx zaten `karar`/`duzeltildi` bekliyor); bitince `/rapor`'daki düzeltilmiş sınav gösterilsin. Ayrıca öğrenci kartında `isim` + `kisilik_ad` ve itiraz balonu hâlâ yok. README dolduruldu (5bf3016).
- 2026-12-19 17:02 · Kişi 2 · SSE sona kadar açık, ilk puanlar korunuyor. Başöğretmen kararları, düzeltmeler, öğrenci itirazları ve rapor görünür. Yerel zor2 ×4 testi 375/1366 px geçti (2/3/5 düzeltildi, 1/4/6 sağlam, 52,1 → 75). Ekip sunucusu denemede zaman aşımına uğradı.
- 2026-12-19 17:14 · Kişi 2 · Ana sayfadan kayıtlı demo kaldırıldı. Örnek sınav artık 10 soruluk 8. sınıf matematik denemesi. Soru önizlemesi ve cevap anahtarı 375/1366 px doğrulandı.
- 2026-12-19 17:20 · Kişi 1 · **Canlıda PDF yükleme hatası düzeltildi:** "Setting up fake worker failed … pdf.worker.min-*.mjs". Neden: frontend konteynerindeki nginx'in mime.types'ında `mjs` yok, worker `application/octet-stream` ile gidiyor, tarayıcı modülü reddediyor. `deploy/frontend.Dockerfile`'a `.mjs` için `application/javascript` eklendi. Sunucuda: `git pull && docker compose up -d --build frontend`, sonra tarayıcıda sert yenileme (Ctrl+F5) ve PDF yükle.
- 2026-12-19 17:34 · Kişi 2 · Hakkında bölümünden "PDF nasıl hazırlanır?" kaldırıldı, kalan iki sütun sola yerleşiyor. Sayfa ilk yüklendiğinde ~2,7 sn açılış animasyonu eklendi (`frontend/Splash.jsx`, `splash.css`; hareket azaltma tercihinde atlanır). 375 px ve masaüstünde denendi, build geçti.
- 2026-12-19 17:39 · Kişi 2 · Ana sayfadan "Örnek sınavı aç" düğmesi kaldırıldı. Başöğretmen metinlerinde (kararlar, özet, düzeltme açıklaması) iç ajan adları yalnız ekranda çevriliyor: Mal → Tembel, Karsit → Karşıt, "avcılar" → "denetçiler"; tarama satırındaki avcı listesi gösterilmiyor (`frontend/names.js`, 3 birim testi). Backend ve API aynı. `zor2` kaydının metinleriyle denendi, build geçti.
