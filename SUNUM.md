# Sunum notları

Jüri sunumu: 5 dk demo + 3 dk soru-cevap. Bu dosya konuşmacı notudur; slayt değildir.

## Yol haritası (sonraki adımlar)

- **Klasik (açık uçlu) sorular.** Şu an yalnız çoktan seçmeli. Sıradaki adım: hoca soruya örnek cevap ve puanlama rubriği ekler; yapay öğrenciler metin cevap yazar, bir hakem agent cevapları rubriğe göre puanlar. Karşıt soruyu çözmek yerine "soru iki türlü okunabilir mi, rubrik eksik mi?" diye bakar. İstatistikler (zorluk p, ayırt edicilik D) puan ortalamasıyla aynen çalışır; şıka bağlı olanlar (ölü çeldirici, Mal'ın yüzeysel ipuçları) klasikte devre dışı kalır.
  - Neden bugün yok: modeller (Sonnet, Haiku) bunu yapabiliyor. Ama giriş modeli, istatistik ve arayüz şık üzerine kurulu. 8 saatte çalışan ürünü riske atmak yerine çoktan seçmeliyi sağlam bitirmeyi seçtik.

## Olası jüri soruları

- **"Neden yalnız test?"** → Yukarıdaki klasik soru maddesi. Mimari genişleyebilir: yeni soru tipi için yeni bir hakem agent'ı ve rubrik alanı yeterli. Başöğretmen döngüsü değişmez.
