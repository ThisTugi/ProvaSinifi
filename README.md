# Prova Sınıfı

- **Takım Numarası:** Group 11 (ZeroCopy)
- **Takım Üyeleri:** Berke Çınar Akkoçan, Enes Arslan, Tuğrahan Avcul
- **Canlı Uygulama URL:** https://group11.gdgoncampusyu.com
- **Sunum / Slayt Linki (varsa):** https://claude.ai/artifact/4zUubRsjLmJzRzuf5Gwk1C (konuşmacı notları: [SUNUM.md](SUNUM.md))

## Test / Demo Hesabı

Giriş gerekmez; hesap yoktur. Ana sayfada **Sınavı Yükle** ile çoktan seçmeli bir sınav PDF'i seçin, sınıf mevcudunu ayarlayın ve analizi başlatın.

Hazır deneme PDF'leri (bilerek hata içerir, hangi soruda ne olduğu [ornek/README.md](ornek/README.md)'de):

- [ornek/tyt_deneme.pdf](ornek/tyt_deneme.pdf): 8 soru; yanlış anahtar, iki doğru şık ve cevabı ele veren soru.
- [ornek/gorselli_deneme.pdf](ornek/gorselli_deneme.pdf): 6 soru, 3'ü grafik/şekilli; biri yalnız şekle bakınca anlaşılan anahtar hatası.

LLM çağırmadan kayıttan oynatma (API): `POST /api/kayitlar/{zor2|gorselli|demo}/oynat`, sonra normal `/akis` ve `/rapor` uç noktaları ([API.md](API.md)).

## Problem ve Çözüm

Sınav sorularındaki hatalar (iki doğru cevap, yanlış cevap anahtarı, belirsiz ifade, cevabı ele veren şık) ancak sınav yapıldıktan sonra, öğrenciler mağdur olunca fark ediliyor. Prova Sınıfı, eğitmenin PDF olarak yüklediği çoktan seçmeli sınavı seviyesi ve kişiliği farklı yapay öğrencilerden oluşan bir sınıfa önceden çözdürür. Şüpheli soruları gerekçesiyle işaretler, düzeltir, düzeltilmiş soruyu sınıfa yeniden çözdürür ve eğitmene soru soru bir sağlık raporu, tahmini sınıf ortalaması ve düzeltilmiş sınav verir.

## Agentic Mimari

Sistem tek bir prompt ile "bu soru hatalı mı" diye sormaz. Bağımsız çalışan yapay öğrencilerin ve denetçilerin cevapları arasındaki anlaşmazlığı sinyal olarak kullanır, şüpheli soruyu araçlarla doğrular, düzeltir ve düzeltmeyi yeniden test eder.

Agent'lar (1 ana agent + 4 alt agent türü; istatistik düz kod). Parantez içindeki adlar arayüzde görünen adlardır:

| Agent | Görevi | Yakaladığı hata |
|---|---|---|
| **Başöğretmen** (orkestratör) | Bulguları, istatistiği ve öğrenci itirazlarını tartar; araçlarla işaretler, düzeltir, tekrar test eder, hocaya özet yazar | — |
| **Zeki** (denetçi) | Soruyu adım adım çözer, hesabı `hesapla` aracına yaptırır | Yanlış cevap anahtarı |
| **Karşıt** (denetçi) | Çözmez; anahtar dışında savunulabilir şık ya da belirsizlik arar | İki cevaplı / belirsiz soru |
| **Mal** (arayüzde "Tembel", denetçi) | Konuyu bilmez; en uzun şık, kelime tekrarı gibi yüzeysel ipuçlarıyla tahmin eder (önce kod, gerekirse ucuz LLM) | Cevabı ele veren soru |
| **Sınıf** (4–20 öğrenci) | Seviyesi (İleri / Orta / Temel) ve kişiliği (Titiz, İtirazcı, Aceleci, Ezberci, Sezgici, Kaygılı, Farklı düşünen, Eleyici) farklı, adı ve geçmişi olan öğrenciler sınavı çözer; gerekirse hocaya itiraz yazar. Hangi soruyu bildiğine **kod** karar verir (bkz. aşağı), model yalnız nasıl yanılacağını kişiliğe göre seçer | İstatistik: zorluk p, ayırt edicilik D, ölü çeldirici |

- **Kullanılan LLM Sağlayıcı / Model:** Anthropic Claude. Güçlü roller (Başöğretmen, Zeki, Karşıt) `claude-sonnet-5-5`, ucuz roller (Sınıf, Mal) `claude-haiku-5-5`. Modeller sorulardaki grafik ve şekilleri görsel olarak okur. İstemci OpenAI uyumlu Chat Completions kullanır; sağlayıcı ve modeller yalnız `.env` ile değişir (rol başına ayrı sağlayıcı desteklenir).
- **Agent Araçları (Tools):** Başöğretmen: `isaretle` (soruyu sebepleriyle şüpheli işaretler), `saglam_say`, `soruyu_duzelt` (metin/şık/anahtar), `tekrar_test_et` (düzeltilen soruyu ilgili denetçilere ve sınıfa yeniden çözdürür), `hesapla` (sympy ile güvenli hesap, `eval` yok), `bitir` (hocaya özet). Zeki de `hesapla` kullanır. Tarama (denetçiler + sınıf + istatistik) kodla paralel çalışır; teşhis, düzeltme ve tekrar test kararı Başöğretmen'dedir. Soru başına en çok 2 düzeltme.
- **Bilgi durumu (kodla):** Dil modeli bildiğini "unutamaz"; "zayıf öğrencisin" demek yetmez, Temel öğrenciler bile 100 alıyordu. Bu yüzden kod her öğrenci ve soru için sabit tohumla bir durum seçer: **biliyor** (normal çözer), **kısmen** (o sorudaki tipik öğrenci hatasını yapar: kavram karıştırma, adım atlama, yarım okuma), **bilmiyor** (kişiliğine göre tahmin eder; şık sayısına göre şansla tutturabilir). Oranlar: İleri %85 / %15 / %0, Orta %55 / %35 / %10, Temel %30 / %45 / %25. Gerçek Claude ile zor matematik sınavında model durumlara 120 sorudan 120'sinde uydu; puanlar İleri 9/10, Orta 5–6, Temel 2–5.
- **Kod korumaları:** İşaretlenmemiş soru düzeltilemez; test edilmeden ikinci düzeltme yapılamaz; düzeltmede anahtar şıklardan biri olmalı; şekle/grafiğe dayanan ama görseli gelmeyen soru değer uydurularak düzeltilemez ("görsel eksik" diye hocaya bırakılır).
- **Çok Adımlı Akış:**
  1. Eğitmen sınav PDF'ini yükler. Tarayıcı soruları, şıkları, cevap anahtarını ve sorulara ait grafik/şekilleri ayıklar; eğitmen sınıf mevcudunu seviye gruplarına göre ayarlar.
  2. Denetçiler (Zeki, Karşıt, Mal) ve sınıf sınavı paralel ve bağımsız çözer; gerekçe ve itirazlarını yazar. Her adım canlı (SSE) arayüze akar.
  3. Kod istatistik hesaplar: tahmini ortalama ve %95 aralık, geçme oranı, soru zorluğu p, ayırt edicilik D, şık dağılımı.
  4. Başöğretmen bulguları ve itirazları tartar, her soruyu sağlam ya da şüpheli diye karara bağlar, şüpheli soruyu düzeltir.
  5. Düzeltilmiş soru ilgili denetçilere ve sınıfa yeniden çözdürülür (2. tur). Sonuç canlı olarak önce/sonra karşılaştırmasıyla gösterilir; rapor ve düzeltilmiş sınav veritabanına kaydedilir.

**Mimari akış:**

    UI (React, PDF.js) --REST + SSE--> Backend API (FastAPI) -> Başöğretmen (araç çağıran agent)
                                                |-> Denetçiler: Zeki (+ hesapla), Karşıt, Mal   (paralel)
                                                |-> Sınıf: 4–20 kişilikli öğrenci              (paralel)
                                                |-> İstatistik (kod)
                                                |-> PostgreSQL (sınavlar, çalışmalar, raporlar)

## Teknoloji Yığını ve Sunucu Yayını

- **Frontend:** React 19 + Vite 7, PDF.js (sınav tarayıcıda okunur; gömülü resimler konumlarına göre ilgili soruya bağlanır, en çok 800 px JPEG'e küçültülür), Lucide React, Manrope. Canlı akış `EventSource` (SSE). 12 birim testi (`cd frontend && node --test`).
- **Backend:** Python 3.12, FastAPI + Uvicorn, httpx (OpenAI uyumlu LLM istemcisi: paralel çağrı sınırı, 429/5xx tekrar, JSON şema doğrulama, metin + görsel mesaj), pydantic, sympy, asyncpg. Canlı akış SSE (yeniden bağlanmada `Last-Event-ID`). 87 birim/entegrasyon testi (sahte LLM ile) ve elle hesaplanmış değerlerle 15 bağımsız istatistik testi.
- **Veritabanı:** PostgreSQL 16. Sınavlar oluşturulunca, çalışmalar (tüm olay akışı + rapor) bitince yazılır; sunucu yeniden başlasa da rapor ve akış geri gelir. Canlı akış bellekte yürür; veritabanına ulaşılamazsa uygulama bellek içi çalışmaya devam eder (`/api/health` → `veritabani`).
- **Deploy Yöntemi:** Sunucudaki Nginx (reverse proxy, HTTPS) + Docker Compose (PostgreSQL, backend, frontend, iç Nginx) tek sunucuda. SSE için `proxy_buffering off`. Adımlar: [deploy/KURULUM.md](deploy/KURULUM.md).
- **Kullanılan Hazır Template / Starter / MCP (varsa):** Yok; şablon kullanılmadı.

## Güvenlik Önlemleri

- Sunucu varsayılan şifresi değiştirildi; güvenlik duvarında (ufw) yalnızca 22, 80 ve 443 portları açık.
- HTTPS etkin (Let's Encrypt); HTTP istekleri otomatik olarak HTTPS'e yönlendirilir.
- SSH kaba kuvvet denemelerine karşı fail2ban çalışıyor.
- API anahtarları ve gizli bilgiler `.env` dosyasında tutulur, repoya gönderilmez (repo geçmişi sır için tarandı).
- Analiz başlatma uç noktasında IP başına hız sınırı (dakikada 6); istek gövdesi en çok 1 MB; aynı anda en çok 2 çalışma.
- Girdi doğrulama: soru/şık uzunlukları, şık harfleri, anahtar; görseller yalnız `data:image/png|jpeg|webp;base64` ve boyut sınırlı.
- CORS yalnız kendi alan adına açık. Veritabanı ve backend yalnız Docker iç ağında; backend konteyneri root olmayan kullanıcıyla çalışır.
- LLM'in istediği hesaplar `eval` ile değil sympy ile, güvenli biçimde yapılır.

## Kurulum ve Çalıştırma (Lokal)

1. `.env.example` dosyasını `.env` olarak kopyalayıp gerekli anahtarları girin.
   LLM: `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL_GUCLU`, `LLM_MODEL_UCUZ` (Claude için `LLM_JSON_MODU=false`). `DATABASE_URL` boşsa bellek içi çalışır.
2. Bağımlılıkları yükleyin ve uygulamayı başlatın:
   - Backend: `cd backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/uvicorn app.main:app --reload --port 8000` (Windows: `.venv\Scripts\...`)
   - Frontend (Node 22.12+): `cd frontend && npm ci && npm run dev` (API'yi `127.0.0.1:8000`'e yönlendirir)
   - Hepsi birlikte (Docker): `docker compose up -d --build` (`.env`'de `POSTGRES_PASSWORD` gerekli)
   - Testler: `cd backend && pip install -r requirements-dev.txt && python -m pytest -q tests` · `python -m pytest tests` (repo kökü) · `cd frontend && node --test`

## Bilinen Kısıtlar (varsa)

- Yalnız çoktan seçmeli sorular (2–6 şık), sınav başına 1–30 soru.
- PDF metin tabanlı olmalı: tek sütun, "1. Soru … A) … B) …" biçimi; OCR yok, taranmış ya da fotoğrafı çekilmiş sınavlar okunmaz. Cevap anahtarı PDF sonunda "Cevap Anahtarı 1-B 2-A" biçiminde verilebilir, eksikler ekranda tamamlanır.
- Görsel olarak yalnız PDF'e gömülü resimler bulunur; PDF'e çizgi olarak çizilmiş (vektör) şekiller soruya bağlanmaz.
- Zorluk ve ortalama tahmini yaklaşık bir göstergedir; sistemin asıl amacı hatalı ve belirsiz soruları yakalamaktır. Bilgi durumu oranları sabit varsayımdır; gerçek sınav sonuçlarıyla kalibre edilmemiştir.

## Yol Haritası

- **Klasik (açık uçlu) sorular:** hoca örnek cevap ve rubrik girer, yapay öğrenciler metin cevap yazar, hakem agent rubriğe göre puanlar; Karşıt belirsiz ifade ve eksik rubrik arar. Ayrıntı: [SUNUM.md](SUNUM.md).
- **Taranmış / fotoğraflı sınavlar ve vektör şekiller:** sayfayı görsel olarak modele verip soruları ve şekilleri oradan ayıklamak.
- **Gerçek sınav sonuçlarıyla kıyas:** sınav yapıldıktan sonra gerçek doğru oranlarını tahminle karşılaştırıp sınıf modelini kalibre etmek.
