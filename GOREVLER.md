# Görev dağılımı

Herkes kendi klasöründe çalışır; başkasının klasörüne dokunmadan önce sahibine sorar. Ortak dosyalar: `API.md` (değişiklik herkese duyurulur), `HANDOFF.md` (herkes kendi satırını **Durum** bölümüne ekler).

| Kişi | Rol | Sahip olduğu yerler |
|---|---|---|
| **Kişi 1:** _ad_ | Backend ve agent'lar | `backend/` |
| **Kişi 2:** _ad_ | Frontend | `frontend/` |
| **Kişi 3:** _ad_ | Deploy, güvenlik ve kalite | `docker-compose.yml`, `deploy/`, `tests/`, `ornek/`, `README.md` |

## Buluşmalar

| Saat | Ne |
|---|---|
| 12:30 | `API.md` birlikte okunur, onaylanır. Herkes başlar. |
| 13:00 | Karşıt testi sonucu → fikir kesin ya da B planı. Boş iskelet canlıda. |
| 15:00 | İlk entegrasyon: gerçek backend + gerçek frontend canlı sunucuda uçtan uca bir kez. |
| 17:00 | Özellikler tamam. Kişi 1 diğerlerine 10 dk mimari turu verir (soru-cevap hazırlığı). |
| 18:00 | **Yeni özellik yok.** Mock veriler kalkmış olmalı. Son deploy, prova, yedek ekran kaydı. |
| 19:00 | Code freeze, repo public, teslim formu. |

---

## Kişi 1: Backend ve agent'lar

**Görevler**
1. `backend/` iskeleti: FastAPI, `/api/health`, `.env`'den ayar okuma, PostgreSQL bağlantısı.
2. LLM istemcisi: paralel çağrı sınırı (`MAX_PARALEL_CAGRI`), 429'da bekle-tekrar dene, yapılandırılmış JSON çıktı + doğrulama + bir kez yeniden deneme.
3. Alt agent'lar: Zeki (+ sympy `hesapla`), Karşıt, Mal (önce kod sezgileri, sonra küçük LLM), Sınıf (seviye şablonu, tüm sınav tek çağrı). Acele zaman kalırsa.
4. Başöğretmen: tool-calling döngüsü, şüpheli soru sinyalleri (`HANDOFF.md`), yalnız işaretli soruları düzelt, en çok 2 tur.
5. İstatistik **kodla**: ortalama + aralık, soru zorluğu p, ayırt edicilik D, şık dağılımı.
6. `API.md`'deki uç noktalar ve SSE olayları; her adımda `karar` olayı gönder (frontend'deki karar paneli bunu gösterir).

**Claude Code'a yapıştırılacak prompt**

```
Prova Sınıfı projesindesin. Önce CLAUDE.md, HANDOFF.md, API.md ve GOREVLER.md'yi oku.
Ben Kişi 1'im: backend ve agent'lardan sorumluyum, yalnız backend/ klasöründe çalışıyorum.
Hedef: API.md'deki sözleşmeye birebir uyan bir FastAPI backend'i ve HANDOFF.md'deki
agent mimarisi (Başöğretmen + Zeki, Karşıt, Mal, Sınıf; istatistik düz kod).
Sıra: (1) iskelet + /api/health + .env okuma, (2) LLM istemcisi (paralel sınır, 429 tekrar,
JSON doğrulama), (3) alt agent'lar, (4) Başöğretmen döngüsü, (5) istatistik, (6) SSE akışı.
Her adımı küçük commit'lerle bitir, push et ve HANDOFF.md'nin Durum bölümüne bir satır ekle.
Hiçbir cevabı sabit yazma; eval/exec kullanma; API anahtarını koda yazma.
```

---

## Kişi 2: Frontend

**Görevler**
1. `frontend/` iskeleti: React + Vite, `/api` istekleri için Vite proxy.
2. Sınav giriş ekranı: soru ekle/sil, şıklar, anahtar; "Örnek sınavı yükle" düğmesi (`/api/ornek-sinav`).
3. Sınıf ekranı: oturma düzeni, her öğrenciye avatar ve kişilik (Zeki, Karşıt, Mal, Acele + 10 sınıf öğrencisi), cevapları balon olarak gösterme, soruların `bekliyor → supheli → duzeltiliyor → saglam` renk geçişi.
4. **Karar paneli:** Başöğretmen'in `karar` olaylarını canlı listeler. "Neden agent?" sorusunun görsel cevabı.
5. Rapor ekranı: tahmini ortalama (önce/sonra, aralıkla), histogram, soru kartları (zorluk, ayırt edicilik, bulgular, eski/yeni soru).
6. Mobil uyumlu görünüm (bonus). Jenerik "AI şablonu" görünümünden kaçın.

**Claude Code'a yapıştırılacak prompt**

```
Prova Sınıfı projesindesin. Önce CLAUDE.md, HANDOFF.md, API.md ve GOREVLER.md'yi oku.
Ben Kişi 2'yim: frontend'den sorumluyum, yalnız frontend/ klasöründe çalışıyorum.
Hedef: React + Vite ile, API.md'deki uç noktaları ve SSE olaylarını kullanan bir arayüz:
sınav giriş ekranı, kişilikli öğrencilerin oturduğu canlı sınıf ekranı, Başöğretmen'in
karar paneli ve rapor ekranı (ortalama önce/sonra, histogram, soru kartları).
Backend hazır olana kadar API.md'deki örnek olaylarla bir mock SSE kaynağı kullan,
ama mock'u tek bir dosyada tut ve bir ayarla kapatılabilir yap; 18:00'dan önce tamamen kaldırılacak.
Tasarım özgün olsun, jenerik AI şablonu gibi durmasın; mobilde de düzgün görünsün.
Küçük commit'ler at, push et ve HANDOFF.md'nin Durum bölümüne bir satır ekle.
```

---

## Kişi 3: Deploy, güvenlik ve kalite

**Görevler**
1. **12:30–13:00:** Sunucuya bağlan, Docker + Docker Compose kur. `docker-compose.yml` (backend, frontend build, PostgreSQL, Nginx). Nginx: `/` → frontend, `/api` → backend; SSE için `proxy_buffering off;`, `proxy_read_timeout 300s;`. Boş iskelet `groupX.gdgoncampusyu.com`'da açılsın.
2. **Karşıt testi (13:00'a kadar):** `HANDOFF.md`'deki 3 soruluk test. Sonucu takıma bildir.
3. `ornek/`: demo sınavı (5–6 soru): bilerek iki cevaplı, yanlış anahtarlı, ipucu veren ve temiz sorular. Her güncellemeden sonra 3–4 kez çalıştırıp hataların hâlâ yakalandığını kontrol et.
4. Güvenlik: `.env` sunucuda, repoda değil; `git log -p | grep -i key` ile geçmiş kontrolü; istek gövdesine boyut/uzunluk sınırı; `/calistir` için IP başına basit hız sınırı; CORS yalnız kendi alan adı.
5. `tests/`: istatistik fonksiyonları için birkaç birim testi (bilinen girdide bilinen ortalama/p/D).
6. `README.md`: hackathon şablonunu doldur (takım, canlı URL, "Giriş gerekmiyor", problem/çözüm, agentic mimari + `UI -> Başöğretmen -> Alt agent'lar/Araçlar -> DB` akışı, teknoloji, kurulum, kısıtlar). Demo senaryosu ve 18:00'de yedek ekran kaydı.

**Claude Code'a yapıştırılacak prompt**

```
Prova Sınıfı projesindesin. Önce CLAUDE.md, HANDOFF.md, API.md ve GOREVLER.md'yi oku.
Ben Kişi 3'üm: deploy, güvenlik ve kaliteden sorumluyum; docker-compose.yml, deploy/,
tests/, ornek/ ve README.md benim.
Sıra: (1) docker-compose.yml (backend, frontend, postgres, nginx) ve deploy/nginx.conf
(SSE için proxy_buffering off, proxy_read_timeout 300s); sunucuda çalıştırma adımlarını
deploy/KURULUM.md'ye yaz. (2) HANDOFF.md'deki Karşıt testi için küçük bir betik.
(3) ornek/ altında demo sınavı (iki cevaplı, yanlış anahtarlı, ipucu veren ve temiz sorular).
(4) Güvenlik kontrolleri: repo geçmişinde sır taraması, istek boyut sınırı, hız sınırı, CORS.
(5) tests/ altında istatistik birim testleri. (6) README.md'yi hackathon şablonuna göre doldur.
Sunucu şifresini ya da API anahtarını hiçbir dosyaya yazma.
Küçük commit'ler at, push et ve HANDOFF.md'nin Durum bölümüne bir satır ekle.
```
