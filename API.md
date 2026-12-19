# API sözleşmesi (taslak)

Backend ile frontend arasındaki tek doğru kaynak. Değiştiren kişi diğerlerine haber verir. Tüm yollar `/api` altında.

## Veri biçimleri

```json
// Soru
{ "id": 3, "metin": "…", "siklar": { "A": "…", "B": "…", "C": "…", "D": "…" }, "anahtar": "B" }
```

## Uç noktalar

| Yöntem | Yol | Gövde / Cevap |
|---|---|---|
| POST | `/api/sinav` | `{ "baslik": "…", "sorular": [Soru] }` → `{ "sinav_id": "…" }` |
| GET | `/api/sinav/{id}` | Sınav + son rapor |
| POST | `/api/sinav/{id}/calistir` | `{ "hedef_ortalama": [50, 60] }` (isteğe bağlı) → `{ "calisma_id": "…" }` |
| GET | `/api/calisma/{id}/akis` | SSE olay akışı (aşağıda) |
| GET | `/api/calisma/{id}/rapor` | Rapor JSON'u |
| GET | `/api/ornek-sinav` | Demo için hazır sınav (yalnız sorular; cevaplar canlı üretilir) |

## SSE olayları

Her olay `data:` satırında tek JSON; `tip` alanına göre ayrılır.

```json
{ "tip": "basladi", "ogrenciler": [ { "ad": "Zeki", "rol": "avci" }, { "ad": "Ogrenci-1", "rol": "sinif", "seviye": "guclu" } ] }
{ "tip": "ogrenci_cevapladi", "ogrenci": "Mal", "soru": 3, "cevap": "C", "gerekce": "En uzun şık bu." }
{ "tip": "karar", "metin": "3. soruyu işaretledim: Karşıt B'yi de savundu, güçlüler B/D'ye bölündü.", "arac": "avcilari_calistir" }
{ "tip": "soru_durumu", "soru": 3, "durum": "supheli", "sebepler": ["iki_cevapli"] }
{ "tip": "duzeltildi", "soru": 3, "eski": Soru, "yeni": Soru, "aciklama": "…" }
{ "tip": "soru_durumu", "soru": 3, "durum": "saglam" }
{ "tip": "istatistik", "tur": 1, "ortalama": 34.0, "aralik": [28, 41] }
{ "tip": "bitti", "rapor_url": "/api/calisma/{id}/rapor" }
{ "tip": "hata", "mesaj": "…" }
```

`durum`: `bekliyor` | `supheli` | `duzeltiliyor` | `saglam`.
`sebepler`: `yanlis_anahtar` | `iki_cevapli` | `belirsiz` | `ipucu_veriyor` | `negatif_ayirt_edicilik` | `olu_celdirici`.

## Rapor

```json
{
  "sinav_id": "…",
  "turlar": [ { "tur": 1, "ortalama": 34.0, "aralik": [28, 41], "gecme_orani": 0.3 } ],
  "sorular": [
    { "id": 3, "durum": "saglam", "zorluk_p": 0.55, "ayirt_edicilik_d": 0.4,
      "sik_dagilimi": { "A": 1, "B": 5, "C": 0, "D": 4 },
      "bulgular": [ { "kim": "Karsit", "sebep": "iki_cevapli", "aciklama": "…" } ],
      "duzeltme": { "eski": Soru, "yeni": Soru } }
  ],
  "ozet": "Başöğretmen'in yorumu (metin)"
}
```
