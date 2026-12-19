# API sözleşmesi

Backend ile frontend arasındaki tek doğru kaynak. Değiştiren kişi diğerlerine haber verir. Tüm yollar `/api` altında.

## Veri biçimleri

```json
// Soru
{ "id": 3, "metin": "…", "siklar": { "A": "…", "B": "…", "C": "…", "D": "…" }, "anahtar": "B" }
```

Soru kuralları: `id` sınav içinde tekil tam sayı; `metin` 1–2000 karakter; 2–6 şık, harfler tek büyük harf (`A`…`F`), şık metni 1–500 karakter; `anahtar` şıklardan biri. Sınavda 1–30 soru, `baslik` en çok 200 karakter.

İsteğe bağlı `gorsel` (2026-12-19, yalnız ekleme): sorunun şekli/grafiği, `data:image/jpeg|png|webp;base64,…`, en çok 350.000 karakter (~250 KB). Tüm istek gövdesi 1 MB'ı geçemez (Nginx), bu yüzden frontend görseli en çok ~800 px genişliğe küçültüp JPEG (kalite ~0,8) gönderir. Görsel tüm agent'lara (Zeki, Karşıt, Mal, Sınıf, Başöğretmen) gider; `basladi.sorular`, `duzeltildi.eski/yeni` ve raporda da aynen döner. Metni "şekil/grafik/tablo…" diyen ama görseli olmayan soruyu Başöğretmen düzeltmez, "görsel eksik" diye şüpheli bırakır (veri uydurmaz). Görselli kayıt: `POST /api/kayitlar/gorselli/oynat`.

Hata cevapları: `{ "detail": "…" }` (FastAPI). 404 bulunamadı, 422 geçersiz gövde, 429 aynı anda çok fazla çalışma, 503 LLM ayarlı değil.

## Uç noktalar

| Yöntem | Yol | Gövde / Cevap |
|---|---|---|
| POST | `/api/sinav` | `{ "baslik": "…", "sorular": [Soru] }` → `{ "sinav_id": "…" }` |
| GET | `/api/sinav/{id}` | `{ "sinav_id", "baslik", "sorular": [Soru], "son_calisma_id": "…" \| null, "son_rapor": Rapor \| null }` |
| POST | `/api/sinav/{id}/calistir` | Gövde tamamen isteğe bağlı: `{ "hedef_ortalama": [50, 60], "sinif_mevcudu": 10, "avcilar": ["Zeki", "Karsit", "Mal"] }` → `{ "calisma_id": "…" }` |
| GET | `/api/calisma/{id}/akis` | SSE olay akışı (aşağıda) |
| GET | `/api/calisma/{id}/rapor` | 200 Rapor JSON'u; çalışma sürüyorsa 202 `{ "durum": "calisiyor" }`; hata ile bittiyse 200 `{ "durum": "hata", "mesaj": "…" }` |
| GET | `/api/ornek-sinav` | Demo için hazır sınav `{ "baslik", "sorular": [Soru] }` (yalnız sorular ve anahtar; öğrenci cevapları canlı üretilir) |
| GET | `/api/health` | `{ "durum": "ok", "llm_ayarli": true, … }` |
| GET | `/api/kayitlar` | Kayıtlı çalışmalar: `[{ "ad": "demo", "baslik", "soru_sayisi", "sure_sn", "kaydedildi", "modeller" }]` |
| POST | `/api/kayitlar/{ad}/oynat?hiz=1` | Kayıtlı çalışmayı **LLM çağırmadan** oynatır → `{ "sinav_id", "calisma_id", "tekrar_oynatma": true }`. Sonra normal `/akis` ve `/rapor`. `hiz` 0.25–20 (2 = iki kat hızlı); 404 kayıt yok |

`/calistir` alanları: `sinif_mevcudu` 4–20 (varsayılan 10; %20 güçlü, %30 zayıf, kalan orta). `avcilar` `Zeki` / `Karsit` / `Mal` alt kümesi (varsayılan hepsi). `hedef_ortalama` yalnız Başöğretmen'e bağlam olarak verilir.

**Tekrar oynatma (demo):** LLM kotası dar olduğu için jüri demosu kayıttan oynatılabilir. Akış canlıyla aynı olayları aynı aralıklarla verir (iki olay arası en çok 20 sn); farkı: `basladi` olayında ve raporda `"tekrar_oynatma": true`. Frontend bunu görünce küçük bir "Kayıttan" rozeti göstermeli (jüriye dürüst). Canlı çalışma kaydetmek: backend'de `python -m scripts.kaydet --ad demo --mevcut 10` ya da `.env`'de `OTOMATIK_KAYIT_ADI=son`.

## SSE olayları

Her olay `id: <sıra>` ve `data:` satırında tek JSON; `tip` alanına göre ayrılır. Akışa sonradan bağlanan ya da kopup yeniden bağlanan istemci baştan (ya da `Last-Event-ID`'den sonra) tüm olayları alır. 15 sn'de bir `: canli` yorum satırı gelir. Akış `bitti` ya da `son: true` olan `hata` olayıyla kapanır.

```json
{ "tip": "basladi", "sorular": [Soru], "ogrenciler": [ { "ad": "Zeki", "rol": "avci" }, { "ad": "Ogrenci-1", "rol": "sinif", "seviye": "guclu", "isim": "Elif", "kisilik": "titiz", "kisilik_ad": "Titiz", "ayrinti": "Matematik olimpiyatına hazırlanıyor, sözel sorularda sabırsız." } ] }
{ "tip": "ogrenci_cevapladi", "ogrenci": "Mal", "soru": 3, "cevap": "C", "gerekce": "En uzun şık bu." }
{ "tip": "karar", "metin": "3. soruyu işaretledim: Karşıt B'yi de savundu, güçlüler B/D'ye bölündü.", "arac": "avcilari_calistir" }
{ "tip": "soru_durumu", "soru": 3, "durum": "supheli", "sebepler": ["iki_cevapli"] }
{ "tip": "duzeltildi", "soru": 3, "eski": Soru, "yeni": Soru, "aciklama": "…" }
{ "tip": "soru_durumu", "soru": 3, "durum": "saglam" }
{ "tip": "istatistik", "tur": 1, "ortalama": 34.0, "aralik": [28, 41] }
{ "tip": "bitti", "rapor_url": "/api/calisma/{id}/rapor" }
{ "tip": "hata", "mesaj": "…", "son": false }
```

- `ogrenci_cevapladi.cevap` `null` olabilir (öğrenci boş bıraktı / geçersiz cevap). Avcı adları: `Zeki`, `Karsit`, `Mal`; sınıf: `Ogrenci-1`…`Ogrenci-N`. Tekrar testte aynı öğrenciler aynı soruya yeniden cevap verir.
- `karar.arac`: `avcilari_calistir` | `istatistik_hesapla` | `isaretle` | `saglam_say` | `soruyu_duzelt` | `tekrar_test_et` | `kural` | `bitir`.
- `istatistik` tur 1 taramadan sonra; düzeltme yapıldıysa tur 2 en sonda.
- `hata` `son: false` ise uyarıdır (bir avcı ya da öğrenci düştü), akış sürer; `son: true` ise çalışma bitmiştir.

`durum`: `bekliyor` | `supheli` | `duzeltiliyor` | `saglam`.
`sebepler`: `yanlis_anahtar` | `iki_cevapli` | `belirsiz` | `ipucu_veriyor` | `negatif_ayirt_edicilik` | `olu_celdirici`.

## Rapor

```json
{
  "sinav_id": "…",
  "turlar": [ { "tur": 1, "ortalama": 34.0, "aralik": [28, 41], "gecme_orani": 0.3 } ],
  "sorular": [
    { "id": 3, "durum": "saglam", "zorluk_p": 0.55, "ayirt_edicilik_d": 0.4,
      "sik_dagilimi": { "A": 1, "B": 5, "C": 0, "D": 4, "bos": 0 },
      "bulgular": [ { "kim": "Karsit", "sebep": "iki_cevapli", "aciklama": "…" } ],
      "duzeltme": { "eski": Soru, "yeni": Soru, "aciklama": "…", "tekrar_test": "temiz" } }
  ],
  "ozet": "Başöğretmen'in yorumu (metin)"
}
```

- `turlar`: düzeltme yoksa yalnız tur 1; varsa tur 2 (düzeltilmiş sınavla).
- `durum` son hâl: `saglam` ya da `supheli` (düzeltilemedi, hoca bakmalı).
- `duzeltme` düzeltilmeyen soruda `null`. `tekrar_test`: `"temiz"` | `"sorun sürüyor: …"` | `"test edilemedi"`.
- `ayirt_edicilik_d` sınıfta güçlü ya da zayıf öğrenci kalmadıysa `null`. `kim` değerlerine `Istatistik` de eklenir.

**Öğrenci kişilikleri (2026-12-19):** Sınıf öğrencilerinde `isim`, `kisilik` (titiz, itirazci, aceleci, ezberci, sezgici, kaygili, farkli, eleyici), `kisilik_ad` ve `ayrinti` var (20 öğrenciye kadar hepsi benzersiz; her sınıfta en az bir itirazcı). `ad` (`Ogrenci-N`) olaylarda kimlik olarak aynen kalır. `ogrenci_cevapladi` olayında isteğe bağlı `itiraz` alanı: öğrencinin hocaya itirazı (ör. "Hocam 45 ve 51 ikisi de olur"). Frontend isim + kişiliği kartta, itirazı konuşma balonu olarak gösterebilir.
