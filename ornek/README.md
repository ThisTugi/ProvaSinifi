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

6 soru; 1–3 grafik/şekil (PNG, kaynak `gorselli/`), 4–6 yalnız metin. Okuyucu 6/6 soruyu ve anahtarı okuyor; **görseller okunmuyor** (PDF'ten yalnız metin alınır, `Soru` modelinde görsel alanı yok). Bu deneme o sınırı göstermek için:

| Soru | Durum | Ayrıntı |
|---|---|---|
| 1 | temiz (görsel gerekli) | En çok Mart 55, en az Şubat 25 → 30 (C) |
| 2 | `yanlis_anahtar` (görsel gerekli) | Açılar 50° ve 60° → x = 70 (C); anahtar B (60) |
| 3 | temiz (görsel gerekli) | 40 × %30 = 12 (C) |
| 4 | `yanlis_anahtar` (metin) | 4 × 9 = 36 (B); anahtar D (18) |
| 5, 6 | temiz | 0 °C (C), 4 × 5 = 20 (D) |

Beklenen: 4. soru (metin) yakalanır. 1–3'te öğrenciler şekli görmeden tahmin eder; Başöğretmen bunları "belirsiz / bilgi eksik" diye işaretleyebilir ama 2. sorudaki asıl anahtar hatasını görselsiz kanıtlayamaz. Görsel girişi yol haritasında.
