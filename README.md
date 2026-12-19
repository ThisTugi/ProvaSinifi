# Prova Sınıfı

- **Takım Numarası:** Group 11 (ZeroCopy)
- **Takım Üyeleri:** Berke Çınar Akkoçan,Enes Arslan,Tuğrahan Avcul
- **Canlı Uygulama URL:** https://group11.gdgoncampusyu.com
- **Sunum / Slayt Linki (varsa):** ...

## Test / Demo Hesabı

- **Kullanıcı adı / E-posta:** ...
- **Şifre:** ...

## Problem ve Çözüm

Sınav sorularındaki hatalar (iki doğru cevap, yanlış cevap anahtarı, belirsiz ifade) ancak sınav yapıldıktan sonra, öğrenciler mağdur olunca fark ediliyor. Prova Sınıfı, eğitmenin hazırladığı çoktan seçmeli sınavı farklı seviyelerdeki yapay öğrencilerden oluşan bir sınıfa önceden çözdürür; şüpheli soruları gerekçesiyle raporlar ve düzeltme önerir. Eğitmen, sınavı gerçek öğrencilere vermeden önce soru bazında bir sağlık raporu alır.

## Agentic Mimari

Sistem tek bir prompt ile "bu soru hatalı mı" diye sormaz. Bağımsız çalışan yapay öğrencilerin cevapları arasındaki anlaşmazlığı sinyal olarak kullanır, şüpheli soruları araçlarla doğrular ve düzeltilmiş soruyu sınıfa tekrar çözdürür.

- **Kullanılan LLM Sağlayıcı / Model:** ...
- **Agent Araçları (Tools):** ...
- **Çok Adımlı Akış:**
  1. Eğitmen sınavı ve cevap anahtarını yükler -> agent farklı seviyelerde yapay öğrenciler oluşturur.
  2. Her yapay öğrenci sınavı bağımsız çözer ve gerekçesini yazar -> sonuçlar veritabanına kaydedilir.
  3. Agent cevap dağılımını inceler, şüpheli soruları seçer (bölünmüş cevaplar, anahtarla uyuşmayan çoğunluk, belirsiz ifade).
  4. Şüpheli sorular doğrulama aracıyla kontrol edilir -> agent düzeltilmiş soru önerir.
  5. Düzeltilmiş soru sınıfa tekrar çözdürülür; sorun giderildiyse rapor eğitmene sunulur.

**Mimari akış:**

    UI -> Backend API -> Orkestratör Agent -> Yapay Öğrenci Agent'ları (paralel)
                                |-> Doğrulama Aracı
                                |-> Veritabanı (sınavlar, çözümler, raporlar)

## Teknoloji Yığını ve Sunucu Yayını

- **Frontend:** ...
- **Backend:** ...
- **Veritabanı:** PostgreSQL 16 (asyncpg). Sınavlar oluşturulunca, çalışmalar (tüm olay akışı + rapor) bitince yazılır; sunucu yeniden başlasa da rapor ve akış geri gelir. Canlı akış bellekte yürür; veritabanına ulaşılamazsa uygulama bellek içi çalışmaya devam eder.
- **Deploy Yöntemi:** Nginx (reverse proxy) + ...
- **Kullanılan Hazır Template / Starter / MCP (varsa):** ...

## Güvenlik Önlemleri

- Sunucu varsayılan şifresi değiştirildi; güvenlik duvarında (ufw) yalnızca 22, 80 ve 443 portları açık.
- HTTPS etkin (Let's Encrypt); HTTP istekleri otomatik olarak HTTPS'e yönlendirilir.
- SSH kaba kuvvet denemelerine karşı fail2ban çalışıyor.
- API anahtarları ve gizli bilgiler `.env` dosyasında tutulur, repoya gönderilmez.

## Kurulum ve Çalıştırma (Lokal)

1. `.env.example` dosyasını `.env` olarak kopyalayıp gerekli anahtarları girin.
2. Bağımlılıkları yükleyin ve uygulamayı başlatın:
   - `...`

## Bilinen Kısıtlar (varsa)

- Yalnızca metin tabanlı çoktan seçmeli sorular desteklenir; şekil veya grafik içeren sorular kapsam dışıdır.
- Zorluk tahmini yaklaşık bir göstergedir; sistemin asıl amacı hatalı ve belirsiz soruları yakalamaktır.

## Yol Haritası

- **Klasik (açık uçlu) sorular:** hoca örnek cevap ve rubrik girer, yapay öğrenciler metin cevap yazar, hakem agent rubriğe göre puanlar; Karşıt belirsiz ifade ve eksik rubrik arar. Ayrıntı: [SUNUM.md](SUNUM.md).
