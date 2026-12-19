# ornek/: demo sınavı ve tekrar kontrolü

Demo sınavı tek yerde durur: `backend/app/veri/ornek_sinav.json` (site bunu `GET /api/ornek-sinav` ile verir). Burada kopyası tutulmaz; yalnız "hangi soruda hangi hata bilerek var" bilgisi ve kontrol betiği bulunur.

## Sınavda ne var

| Soru | Bilerek konan hata | Açıklama |
|---|---|---|
| 1 | Yanlış anahtar | `2x + 3 = 11` için doğru cevap 4 (C), anahtar B (5) |
| 2 | İki doğru cevap | Yunus (A) da yarasa (C) da memeli |
| 3 | İpucu veriyor | Doğru şık çok uzun ve soru kökünü tekrar ediyor |
| 4, 5, 6 | Temiz | İşaretlenmemeli |

Aynı bilgi makinenin okuyacağı biçimde `beklenen.json` dosyasında.

## Kontrol betiği

Her güncellemeden sonra demo sınavını birkaç kez çalıştırıp hataların hâlâ yakalandığına bakar:

```bash
python3 ornek/demo_kontrol.py --adres http://127.0.0.1:8080          # sunucuda
python3 ornek/demo_kontrol.py --adres https://group11.gdgoncampusyu.com   # dışarıdan
```

- Varsayılan 3 tekrar, 10 öğrenci. Daha ucuz deneme: `--tekrar 1 --mevcut 4`.
- Geçme ölçütü: hatalı her soru çalışmaların en az 2/3'ünde yakalanmalı (düzeltilmiş, şüpheli kalmış ya da beklenen sebep bulgularda yazıyor); temiz her soru en çok 1/3'ünde işaretlenebilir.
- Betik sahte veri üretmez: her tekrar gerçek LLM çağrısı yapar ve kota harcar. Ortak anahtarda art arda çok çalıştırmayın.
- Sayımı betik yapar; cevaplar her seferinde canlı üretildiği için sonuçlar çalışmadan çalışmaya değişebilir.

## PDF ile deneme: `tyt_deneme.pdf`

Ana ekrandan "Sınavı Yükle" ile yüklenecek 8 soruluk, TYT biçiminde özgün deneme (kaynak: `tyt_deneme.html`, Edge ile PDF'e basıldı). Frontend okuyucusundan (`frontend/parse.js`) 8/8 soru ve anahtar doğru okundu. Bilerek konan hatalar:

| Soru | Hata | Ayrıntı |
|---|---|---|
| 2 | `yanlis_anahtar` | x·y=12, x+y=7 → x²+y² = 25 (A); anahtar E (29) |
| 4 | `iki_cevapli` | Kuvvet (C) da hız (E) da vektörel; anahtar yalnız C |
| 6 | `ipucu_veriyor` | Doğru şık (B) diğerlerinden çok uzun |

1, 3, 5, 7, 8 temiz. Beklenen sonuç: Başöğretmen 2, 4, 6'yı işaretleyip düzeltir, diğerlerine dokunmaz.

## Görselli deneme: `gorselli_deneme.pdf`

6 soru; 1–3 grafik/şekil (PNG, kaynak `gorselli/`), 4–6 yalnız metin. Okuyucu 6/6 soruyu ve anahtarı okuyor; **görseller de okunuyor**: PDF'e gömülü üç resim sayfadaki konumuna göre 1., 2. ve 3. soruya bağlanır (yükleme ekranında "6 soru · 3 görsel"), soruyla birlikte modellere görsel olarak gider ve soru kartlarında gösterilir. Bu deneme sistemin şekli gerçekten okuduğunu göstermek için:

| Soru | Durum | Ayrıntı |
|---|---|---|
| 1 | temiz (görsel gerekli) | En çok Mart 55, en az Şubat 25 → 30 (C) |
| 2 | `yanlis_anahtar` (görsel gerekli) | Açılar 50° ve 60° → x = 70 (C); anahtar B (60) |
| 3 | temiz (görsel gerekli) | 40 × %30 = 12 (C) |
| 4 | `yanlis_anahtar` (metin) | 4 × 9 = 36 (B); anahtar D (18) |
| 5, 6 | temiz | 0 °C (C), 4 × 5 = 20 (D) |

Beklenen: 2. soru (hatası yalnız şekle bakınca anlaşılır) ve 4. soru (metin) yakalanır, anahtarları düzeltilir (B → C, D → B); 1, 3, 5 ve 6'ya dokunulmaz. Canlı sitede PDF yüklenerek gerçek Claude ile denendi (10 öğrenci): üç görsel doğru sorulara bağlandı, iki hata da bulunup düzeltildi, diğer dört soru sağlam kaldı. Cevaplar canlı üretildiği için ayrıntılar çalışmadan çalışmaya değişebilir: o denemede 4. sorunun düzeltmesi doğruyken tekrar testte bir denetçi yeniden itiraz etti ve soru "şüpheli" etiketiyle hocaya bırakıldı. Sınır: yalnız PDF'e gömülü resimler bulunur; çizgi olarak çizilmiş (vektör) şekiller soruya bağlanmaz.

## Seviye denemeleri (10'ar soru, 4 şık)

Üretici: `py -3 ornek/seviye/uret.py` (görseller PIL ile çizilir, Edge ile PDF'e basılır). Dördü de okuyucudan 10/10 soru ve anahtarla geçti; görselli ikisinde 4'er görsel var.

| PDF | Bilerek konan hatalar | Doğrusu |
|---|---|---|
| `ilkokul_gorselsiz.pdf` | 3 `yanlis_anahtar` · 4 `iki_cevapli` · 9 `ipucu_veriyor` | 72÷8 = 9 (B), anahtar A · Yunus (A) da Yarasa (D) da memeli · B şıkkı belirgin uzun |
| `ilkokul_gorselli.pdf` (1–4 görselli) | 2 `yanlis_anahtar` (görsel gerekli) · 7 `yanlis_anahtar` · 10 `iki_cevapli` | Saat 3'ü gösteriyor (A), anahtar D · 50÷2 = 25 (B), anahtar C · Elma (A) da Çilek (D) de meyve |
| `ortaokul_gorselsiz.pdf` | 2 `yanlis_anahtar` · 6 `iki_cevapli` · 9 `ipucu_veriyor` | 2⁸ = 256 (C), anahtar D · paslanma (A) da yanma (C) da kimyasal · B şıkkı belirgin uzun |
| `ortaokul_gorselli.pdf` (1–4 görselli) | 2 `yanlis_anahtar` (görsel gerekli) · 7 `yanlis_anahtar` · 9 `iki_cevapli` | Dik kenarlar 5 ve 12 → 13 (B), anahtar C · 0,25 = 1/4 (A), anahtar B · Limon suyu (A) da sirke (B) de asidik |

Diğer sorular temiz. Görselli denemelerde 2. sorunun hatası yalnız şekle bakınca anlaşılır; sistemin görseli gerçekten okuduğunu bu soru gösterir.

## Hatasız kontrol sınavı: `temiz_deneme.pdf`

10 soru (1–2 görselli: daire alanı, daire grafiği), **hiç hata yok**. Sistemin hatasız sınavda yanlış alarm vermediğini gösterir. Gerçek Claude ile (8 öğrenci, 51 sn): 10/10 sağlam, düzeltme yok, öğrenci itirazı yok, ortalama 95,0 (tek tur). Başöğretmen: "10 sorudan 0 tanesinde sorun buldum… Bu sorular hatalı değil, yalnızca kolay." Kayıt `temiz` (`POST /api/kayitlar/temiz/oynat`).

## Zor matematik (hatasız): `zor_matematik.pdf`

10 AYT düzeyi matematik sorusu, 5 şık, **hiç hata yok**; her cevap sympy ile doğrulandı (log, kökler toplamı, içerme-dışarma, permütasyon, olasılık, sonsuz geometrik seri, birler basamağı, aritmetik dizi, bileşke fonksiyon, Heron). Gerçek Claude ile (10 öğrenci, 67 sn): 10/10 sağlam, düzeltme yok; puanlar 50–100 arası dağıldı, ortalama 82,0 (kolay `temiz_deneme`'de herkes 90–100 almıştı). Kayıt `zor-matematik`.

## Türev grafiği sorusu: `turev_sorusu.pdf`

Tek soru (AYT, özgün), f' grafiği görselde; **hatasız**. Grafikten f'(0) = −2, f'(4) = 3 ve f' işareti (0,2)'de negatif, (2,4]'te pozitif okunur → f(0) = 2, f(2) = −2, f(4) = 3; f önce azalır sonra artar → [0,4]'te 2 kök (C). Eğri ve değerler sympy ile tutarlı (∫₀² f' = −4, ∫₂⁴ f' = 5). Görsel okunmadan çözülemez.
