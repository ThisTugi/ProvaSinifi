# Prova Sınıfı

- **Takım Numarası:** Group 11 (ZeroCopy)
- **Takım Üyeleri:** Berke Çınar Akkoçan,Enes Arslan,Tuğrahan Avcul
- **Canlı Uygulama URL:** https://group11.gdgoncampusyu.com
- **Sunum / Slayt Linki (varsa):** https://claude.ai/artifact/4zUubRsjLmJzRzuf5Gwk1C (konuşmacı notları: [SUNUM.md](SUNUM.md))

## Test / Demo Hesabı

Giriş gerekmez; hesap yoktur. Ana sayfadan PDF yükleyin ya da kayıtlı örnek sınavla deneyin. Kayıttan oynatma (LLM çağrısı yapmadan): `POST /api/kayitlar/zor2/oynat`.

## Problem ve Çözüm

Sınav sorularındaki hatalar (iki doğru cevap, yanlış cevap anahtarı, belirsiz ifade) ancak sınav yapıldıktan sonra, öğrenciler mağdur olunca fark ediliyor. Prova Sınıfı, eğitmenin hazırladığı çoktan seçmeli sınavı farklı seviyelerdeki yapay öğrencilerden oluşan bir sınıfa önceden çözdürür; şüpheli soruları gerekçesiyle raporlar ve düzeltme önerir. Eğitmen, sınavı gerçek öğrencilere vermeden önce soru bazında bir sağlık raporu alır.

## Agentic Mimari

Sistem tek bir prompt ile "bu soru hatalı mı" diye sormaz. Bağımsız çalışan yapay öğrencilerin cevapları arasındaki anlaşmazlığı sinyal olarak kullanır, şüpheli soruları araçlarla doğrular ve düzeltilmiş soruyu sınıfa tekrar çözdürür.

Agent'lar (1 ana + alt agent'lar; istatistik düz kod):

| Agent | Görevi | Yakaladığı hata |
|---|---|---|
| **Başöğretmen** (orkestratör) | Bulguları tartar, araçlarla karar verir, düzeltir, tekrar test eder | — |
| **Zeki** | Soruyu adım adım çözer, hesabı `hesapla` aracına yaptırır | Yanlış cevap anahtarı |
| **Karşıt** | Çözmez; anahtar dışında savunulabilir şık ya da belirsizlik arar | İki cevaplı / belirsiz soru |
| **Mal** | Konuyu bilmez; en uzun şık, kelime tekrarı gibi yüzeysel ipuçlarıyla tahmin eder (önce kod, sonra ucuz LLM) | Cevabı ele veren soru |
| **Sınıf** (4–20 öğrenci) | Seviyesi (güçlü/orta/zayıf) ve kişiliği (Titiz, İtirazcı, Sezgici, Eleyici…) farklı öğrenciler sınavı çözer, gerekirse itiraz yazar | İstatistik: zorluk, ayırt edicilik, ölü çeldirici |

- **Kullanılan LLM Sağlayıcı / Model:** Anthropic Claude: güçlü roller (Başöğretmen, Zeki, Karşıt) `claude-sonnet-5-5`, ucuz roller (Sınıf, Mal) `claude-haiku-5-5`. İstemci OpenAI uyumlu Chat Completions kullanır; sağlayıcı ve modeller yalnız `.env` ile değişir (rol başına ayrı sağlayıcı desteklenir).
- **Agent Araçları (Tools):** Başöğretmen'in araçları: `isaretle` (soruyu sebepleriyle şüpheli işaretler), `saglam_say`, `soruyu_duzelt` (metin/şık/anahtar), `tekrar_test_et` (düzeltilen soruyu seçilen avcılara ve sınıfa yeniden çözdürür), `hesapla` (sympy ile güvenli hesap, `eval` yok), `bitir` (hocaya özet). Tarama (avcılar + sınıf + istatistik) kodla paralel çalışır, teşhis/düzeltme/tekrar test kararı Başöğretmen'dedir; en çok 2 tur.
- **Çok Adımlı Akış:**
  1. Eğitmen sınavı ve cevap anahtarını yükler (PDF) -> seviyesi ve kişiliği farklı yapay öğrenciler oluşturulur.
  2. Avcılar (Zeki, Karşıt, Mal) ve sınıf sınavı paralel, bağımsız çözer; gerekçe ve itirazlarını yazar. Her adım canlı (SSE) arayüze akar.
  3. Kod istatistik hesaplar (tahmini ortalama ve %95 aralık, soru zorluğu p, ayırt edicilik D, şık dağılımı).
  4. Başöğretmen bulguları ve itirazları tartar, şüpheli soruyu işaretler ve düzeltir.
  5. Düzeltilmiş soru avcılara ve sınıfa tekrar çözdürülür; sonuç, soru soru sağlık raporu ve düzeltilmiş sınav olarak eğitmene sunulur ve veritabanına kaydedilir.

**Mimari akış:**

    UI (React) --SSE--> Backend API (FastAPI) -> Başöğretmen (araç çağıran agent)
                                    |-> Avcılar: Zeki (+ hesapla), Karşıt, Mal   (paralel)
                                    |-> Sınıf: 4–20 kişilikli öğrenci            (paralel)
                                    |-> İstatistik (kod)
                                    |-> PostgreSQL (sınavlar, çalışmalar, raporlar)

## Teknoloji Yığını ve Sunucu Yayını

- **Frontend:** React 19 + Vite 7, PDF.js (sınavı tarayıcıda PDF'ten okur), Lucide React, Manrope. Canlı akış `EventSource` (SSE).
- **Backend:** Python 3.12, FastAPI + Uvicorn, httpx (OpenAI uyumlu LLM istemcisi: paralel çağrı sınırı, 429 tekrar, JSON şema doğrulama), pydantic, sympy. Canlı akış SSE (yeniden bağlanmada `Last-Event-ID`). 78 birim/entegrasyon testi (sahte LLM ile).
- **Veritabanı:** PostgreSQL 16 (asyncpg). Sınavlar oluşturulunca, çalışmalar (tüm olay akışı + rapor) bitince yazılır; sunucu yeniden başlasa da rapor ve akış geri gelir. Canlı akış bellekte yürür; veritabanına ulaşılamazsa uygulama bellek içi çalışmaya devam eder.
- **Deploy Yöntemi:** Nginx (reverse proxy, HTTPS) + Docker Compose (PostgreSQL, backend, frontend, iç Nginx) tek sunucuda. SSE için `proxy_buffering off`. Adımlar: [deploy/KURULUM.md](deploy/KURULUM.md).
- **Kullanılan Hazır Template / Starter / MCP (varsa):** Yok; şablon kullanılmadı.

## Güvenlik Önlemleri

- Sunucu varsayılan şifresi değiştirildi; güvenlik duvarında (ufw) yalnızca 22, 80 ve 443 portları açık.
- HTTPS etkin (Let's Encrypt); HTTP istekleri otomatik olarak HTTPS'e yönlendirilir.
- SSH kaba kuvvet denemelerine karşı fail2ban çalışıyor.
- API anahtarları ve gizli bilgiler `.env` dosyasında tutulur, repoya gönderilmez (repo geçmişi sır için tarandı).
- Analiz başlatma uç noktasında IP başına hız sınırı (dakikada 6) ve istek gövdesi sınırı (1 MB); aynı anda en çok 2 çalışma.
- CORS yalnız kendi alan adına açık. Veritabanı ve backend yalnız Docker iç ağında; backend konteyneri root olmayan kullanıcıyla çalışır.
- LLM'in ürettiği hesaplar `eval` ile değil sympy ile, güvenli biçimde yapılır.

## Kurulum ve Çalıştırma (Lokal)

1. `.env.example` dosyasını `.env` olarak kopyalayıp gerekli anahtarları girin.
   LLM: `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL_GUCLU`, `LLM_MODEL_UCUZ` (Claude için `LLM_JSON_MODU=false`). `DATABASE_URL` boşsa bellek içi çalışır.
2. Bağımlılıkları yükleyin ve uygulamayı başlatın:
   - Backend: `cd backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/uvicorn app.main:app --reload --port 8000` (Windows: `.venv\Scripts\...`)
   - Frontend (Node 22.12+): `cd frontend && npm ci && npm run dev` (API'yi `127.0.0.1:8000`'e yönlendirir)
   - Hepsi birlikte (Docker): `docker compose up -d --build` (`.env`'de `POSTGRES_PASSWORD` gerekli)
   - Testler: `cd backend && pip install -r requirements-dev.txt && python -m pytest -q tests`

## Bilinen Kısıtlar (varsa)

- Yalnızca metin tabanlı çoktan seçmeli sorular desteklenir; şekil veya grafik içeren sorular kapsam dışıdır.
- Zorluk tahmini yaklaşık bir göstergedir; sistemin asıl amacı hatalı ve belirsiz soruları yakalamaktır.

## Yol Haritası

- **Klasik (açık uçlu) sorular:** hoca örnek cevap ve rubrik girer, yapay öğrenciler metin cevap yazar, hakem agent rubriğe göre puanlar; Karşıt belirsiz ifade ve eksik rubrik arar. Ayrıntı: [SUNUM.md](SUNUM.md).
