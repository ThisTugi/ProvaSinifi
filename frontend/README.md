# Prova Sınıfı

Node 22.12+ ile frontend dizininde npm ci ve npm run dev çalıştırın. API için 127.0.0.1:8000 kullanılır. npm run build çıktısı dist dizinidir.

React, Vite, Lucide React, Manrope (Fontsource) ve PDF.js kullanıldı. Şablon kullanılmadı.

PDF okuyucu tek sütunlu metinlerde 1. Soru metni A) seçenek B) seçenek biçimini bekler. OCR yoktur. PDF sonuna “Cevap Anahtarı 1-B 2-A” eklenebilir. Eksik şıklar mevcut seçiminde tamamlanır. Karakter isimleri görseldir. Cevaplar API üzerinden gelir.

Geliştirmede ekip sunucusuna bağlanmak için frontend/.env.local dosyasında PROVA_API_TARGET=https://group11.gdgoncampusyu.com ayarlanır. Bu durumda analiz başlatıldığında sorular ve cevap anahtarı ekip sunucusuna iletilir. Ayar yoksa Vite yerel 8000 portunu kullanır. Üretimde aynı kaynaktaki /api/ yolu kullanılır.

Sonuçlarda öğrenci ve soru başına yalnız ilk yanıt kullanılır. İlk istatistikte akış kapatılır. Sunucu arka planda yeniden çözüm yapabilir. Özel dağılım tahmini, verisi tam öğrencilerin grup ortalamalarını ağırlıklandırır. Eksik gruba pozitif ağırlık verilirse tahmin gösterilmez. Sunucuya yalnız toplam mevcut gönderilir.
