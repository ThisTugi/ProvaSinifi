# Prova Sınıfı

- **Takım Numarası:** Group 11 (ZeroCopy)
- **Takım Üyeleri:** Berke Çınar Akkoçan, Enes Arslan, Tuğrahan Avcul
- **Canlı Uygulama URL:** https://group11.gdgoncampusyu.com
- **Sunum / Slayt Linki (varsa):** —

## Test / Demo Hesabı

Giriş gerekmiyor. Ana sayfada **Sınavı Yükle** ile çoktan seçmeli bir sınav PDF'i seçin, sınıf mevcudunu ayarlayın ve **Sonuçları getir** deyin.

Hazır deneme PDF'leri `ornek/` klasöründe; hangi soruya bilerek hangi hatanın konduğu [ornek/README.md](ornek/README.md)'de:

- Hatalı sorular içeren: `tyt_deneme.pdf`, `ilkokul_gorselsiz.pdf`, `ilkokul_gorselli.pdf`, `ortaokul_gorselsiz.pdf`, `ortaokul_gorselli.pdf`, `gorselli_deneme.pdf`
- Hiç hata içermeyen (yanlış alarm kontrolü): `temiz_deneme.pdf`, `zor_matematik.pdf`, `turev_sorusu.pdf`

LLM çağırmadan kayıtlı bir çalışmayı oynatmak için (API): `POST /api/kayitlar/{zor2|gorselli|ilkokul-gorselli|ortaokul-gorselsiz|temiz|zor-matematik}/oynat`, ardından normal `/akis` ve `/rapor` uç noktaları ([API.md](API.md)).

## Problem ve Çözüm

Sınav sorularındaki hatalar (iki doğru şık, yanlış cevap anahtarı, doğru cevabın şıklarda olmaması, cevabı ele veren şık) bugün ancak sınavdan sonra, öğrenciler mağdur olunca fark ediliyor. Prova Sınıfı, eğitmenin PDF olarak yüklediği sınavı seviyesi ve kişiliği farklı yapay öğrencilerden oluşan bir sınıfa önceden çözdürür; hatalı soruları gerekçesiyle bulur, düzeltir ve düzeltmeyi sınıfa yeniden çözdürerek doğrular. Eğitmen soru soru bir sağlık raporu, düzeltilmiş sınav ve tahmini sınıf ortalamasını (düzeltmeden önce ve sonra) alır.

## Agentic Mimari

Sistem tek bir prompt ile "bu soru hatalı mı" diye sormaz. Bağımsız çalışan denetçilerin ve yapay öğrencilerin cevapları arasındaki anlaşmazlığı sinyal olarak kullanır; bir orkestratör agent bu sinyalleri araçlarla tartar, soruyu düzeltir ve düzeltmeyi yeniden test eder. İstatistik düz koddur.

| Agent | Görevi | Yakaladığı hata |
|---|---|---|
| **Başöğretmen** (orkestratör) | Bulguları, istatistiği ve öğrenci itirazlarını tartar; araçlarla işaretler, düzeltir, tekrar test eder, hocaya sade dille özet yazar | — |
| **Zeki** (denetçi) | Soruyu adım adım çözer, hesabı `hesapla` aracına yaptırır | Yanlış cevap anahtarı |
| **Karşıt** (denetçi) | Çözmez; anahtar dışında savunulabilir şık ya da belirsizlik arar | İki doğru şık, belirsiz soru |
| **Tembel** (arayüzde "Tembel", denetçi) | Konuyu bilmez; en uzun şık, kelime tekrarı gibi yüzeysel ipuçlarıyla tahmin eder (önce kod, gerekirse LLM) | Cevabı ele veren soru |
| **Sınıf** (4–20 öğrenci) | Seviyesi (İleri / Orta / Temel) ve kişiliği (Titiz, İtirazcı, Aceleci, Ezberci, Sezgici, Kaygılı, Farklı düşünen, Eleyici) farklı öğrenciler sınavı çözer, gerekirse hocaya itiraz yazar | Zorluk, ayırt edicilik, ölü çeldirici |

- **Kullanılan LLM Sağlayıcı / Model:** Anthropic Claude. Başöğretmen, Zeki ve Karşıt `claude-sonnet-5-5`; Sınıf ve Tembel `claude-haiku-5-5`. Modeller sorulardaki grafik ve şekilleri görsel olarak okur. İstemci OpenAI uyumlu Chat Completions kullanır; sağlayıcı ve modeller yalnız `.env` ile değişir.
- **Agent Araçları (Tools):** Başöğretmen: `isaretle` (soruyu sebepleriyle şüpheli işaretler), `saglam_say`, `soruyu_duzelt` (metin/şık/anahtar), `tekrar_test_et` (düzeltilen soruyu ilgili denetçilere ve sınıfa yeniden çözdürür), `hesapla` (sympy ile güvenli hesap, `eval` yok), `bitir` (hocaya özet). Zeki de `hesapla` kullanır.
- **Çok Adımlı Akış:**
  1. Eğitmen sınav PDF'ini yükler -> tarayıcı soruları, şıkları, cevap anahtarını ve sorulara ait grafik/şekilleri ayıklar; eksik anahtar ekranda tamamlanır.
  2. Denetçiler ve sınıf sınavı paralel, bağımsız çözer -> gerekçe ve itirazlar canlı (SSE) arayüze akar; kod istatistik hesaplar (ortalama ve %95 aralık, zorluk p, ayırt edicilik D, şık dağılımı).
  3. Başöğretmen her soruyu sağlam ya da şüpheli diye karara bağlar -> şüpheli soruyu düzeltir -> düzeltilmiş soru sınıfa yeniden çözdürülür (2. tur); sonuç doğrulanınca rapor ve düzeltilmiş sınav eğitmene sunulur ve veritabanına kaydedilir.
- **Gerçekçi sınıf:** Dil modeli bildiğini "unutamadığı" için hangi soruyu bildiğine kod karar verir: her öğrenci ve soru için sabit tohumla **biliyor / kısmen (tipik öğrenci hatası yapar) / bilmiyor (kişiliğine göre tahmin eder)** durumu seçilir (İleri %85/15/0, Orta %55/35/10, Temel %30/45/25). Model yalnız nasıl yanılacağını kişiliğe göre seçer.
- **Kod korumaları:** İşaretlenmemiş soru düzeltilemez; test edilmeden ikinci düzeltme yapılamaz; anahtar şıklardan biri olmalı; şekle dayanan ama görseli gelmeyen soru değer uydurularak düzeltilemez. Ortalama özete modelden değil koddan yazılır.
- **Ölçülen sonuç (gerçek Claude, 7 deneme, 58 soru):** bilerek hatalı yazılan 14 sorunun 14'ü bulunup düzeltildi; 44 sağlam soruda yanlış alarm 0. Kayıtlar `backend/app/veri/kayitlar/`.

## Teknoloji Yığını ve Sunucu Yayını

- **Frontend:** React 19 + Vite 7, PDF.js (sınav tarayıcıda okunur; gömülü resimler konumlarına göre soruya bağlanır ve küçültülüp gönderilir), Lucide React. Canlı akış `EventSource` (SSE).
- **Backend:** Python 3.12, FastAPI + Uvicorn, httpx (paralel çağrı sınırı, 429/5xx tekrar, JSON şema doğrulama, metin + görsel mesaj), pydantic, sympy, asyncpg. SSE yeniden bağlanmada `Last-Event-ID` ile kaldığı yerden devam eder.
- **Veritabanı:** PostgreSQL 16. Sınavlar ve biten çalışmalar (olay akışı + rapor) kaydedilir; sunucu yeniden başlasa da rapor geri gelir. Veritabanına ulaşılamazsa uygulama bellek içi çalışmaya devam eder (`/api/health` → `veritabani`).
- **Deploy Yöntemi:** Docker Compose (PostgreSQL, backend, frontend, iç Nginx) + sunucudaki Nginx reverse proxy (HTTPS, Let's Encrypt). Adımlar: [deploy/KURULUM.md](deploy/KURULUM.md).
- **Kullanılan Hazır Template / Starter / MCP (varsa):** Yok.
- **Güvenlik:**
  - Sunucu varsayılan şifresi değiştirildi; ufw ile yalnız 22, 80, 443 açık; fail2ban çalışıyor; HTTP → HTTPS yönlendirmesi.
  - API anahtarları yalnız sunucudaki `.env`'de; repo geçmişi sır için tarandı.
  - Analiz başlatmada IP başına hız sınırı (dakikada 6), istek gövdesi en çok 1 MB, aynı anda en çok 2 çalışma.
  - Girdi doğrulama (soru/şık uzunluğu, şık harfleri, anahtar; görseller yalnız `data:image/png|jpeg|webp` ve boyut sınırlı); CORS yalnız kendi alan adı.
  - Veritabanı ve backend yalnız Docker iç ağında; backend konteyneri root olmayan kullanıcıyla çalışır.
- **Testler:** 87 backend birim/entegrasyon testi (sahte LLM ile), 15 bağımsız istatistik testi (elle hesaplanmış değerler), 15 frontend testi (PDF okuma, görsel eşleştirme).

## Kurulum ve Çalıştırma (Lokal)

1. `.env.example` dosyasını `.env` olarak kopyalayıp gerekli anahtarları girin (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL_GUCLU`, `LLM_MODEL_UCUZ`; Claude için `LLM_JSON_MODU=false`). `DATABASE_URL` boşsa bellek içi çalışır.
2. Bağımlılıkları yükleyin ve uygulamayı başlatın:
   - Backend: `cd backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/uvicorn app.main:app --reload --port 8000` (Windows: `.venv\Scripts\...`)
   - Frontend (Node 22.12+): `cd frontend && npm ci && npm run dev` (API'yi `127.0.0.1:8000`'e yönlendirir)
   - Hepsi birlikte (Docker): `docker compose up -d --build` (`.env`'de `POSTGRES_PASSWORD` gerekli)
   - Testler: `cd backend && pip install -r requirements-dev.txt && python -m pytest -q tests` · repo kökünde `python -m pytest tests` · `cd frontend && node --test`

## Bilinen Kısıtlar (varsa)

- Yalnız çoktan seçmeli sorular (2–6 şık), sınav başına 1–30 soru. Açık uçlu sorular desteklenmez.
- PDF metin tabanlı ve tek sütunlu olmalı ("1. Soru … A) … B) …"); OCR yok, taranmış ya da fotoğrafı çekilmiş sınavlar okunmaz. Metni formül/görsel olan soru yüklenir ama içeriği okunamaz. Cevap anahtarı PDF sonunda "Cevap Anahtarı 1-B 2-A" biçiminde verilebilir.
- Görsel olarak yalnız PDF'e gömülü resimler bulunur; PDF'e çizgi olarak çizilmiş (vektör) şekiller soruya bağlanmaz.
- Ortalama tahmini yaklaşık bir göstergedir; bilgi durumu oranları seviyeye göre sabittir, soru zorluğuna ve gerçek sınav sonuçlarına göre kalibre edilmemiştir. Sistemin asıl amacı hatalı soruları yakalamaktır.
- Organizasyonun ortak LLM anahtarı kullanıldığı için yoğunlukta çalışma yavaşlayabilir; bu durumda kayıtlı çalışmalar oynatılabilir.
