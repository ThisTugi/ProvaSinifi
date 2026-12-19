# Prova Sınıfı: ajan talimatı

İşe başlamadan önce sırayla oku:
1. `HANDOFF.md`: fikir, mimari, kararlar, güncel durum, sıradaki adım.
2. `API.md`: backend ile frontend arasındaki sözleşme. Değiştirirsen diğer kişilere haber ver.
3. `GOREVLER.md`: kimin hangi dosyalardan sorumlu olduğu.

## Kurallar (hackathon, değişmez)

- Teslim 19:00 (code freeze). 18:00'dan sonra yeni özellik eklenmez, yalnız hata düzeltilir.
- **Sırlar repoya girmez.** API anahtarı yalnız `.env` dosyasında; `.env` `.gitignore`'da. Commit'ten önce `git diff --cached` ile anahtar olmadığını kontrol et.
- **Sahte veya sabit AI yanıtı yok.** Frontend geliştirirken kullanılan mock veriler 18:00'dan önce tamamen kalkar. Demo sınavı hazır olabilir, cevaplar her seferinde canlı üretilir.
- Sayıları (ortalama, zorluk, ayırt edicilik) **kod** hesaplar, LLM değil.
- Hesaplama aracında `eval`/`exec` yok; yalnız sympy.
- Kendi sorumluluk alanının dışındaki dosyaya dokunacaksan önce sahibine sor (`GOREVLER.md`).
- Küçük ve sık commit at, hemen push et. Push'tan önce `git pull --rebase`.
- Anlamlı bir iş bitince `HANDOFF.md` içindeki **Durum** bölümünü güncelle (ne bitti, ne yarım, sıradaki adım). Hesap/token değişirse yeni oturum bu bölümden devam eder.
- Kullanılan hazır şablon/kütüphane varsa `README.md`'de belirt (hackathon kuralı).
