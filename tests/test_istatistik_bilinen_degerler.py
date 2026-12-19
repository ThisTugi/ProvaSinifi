"""İstatistik fonksiyonları için bağımsız kontrol: girdiler elle seçildi,
beklenen değerler elle (kâğıt üstünde) hesaplandı. Sayıları kodun hesapladığını,
LLM'in değil, bu testler güvenceye alır.

Çalıştırma (repo kökünden): backend sanal ortamıyla `python -m pytest tests`
"""
import pytest

from app.istatistik import BOS, sinav_istatistigi, soru_istatistigi
from app.modeller import OgrenciSonucu, Soru


def soru(id_: int, anahtar: str) -> Soru:
    return Soru(id=id_, metin=f"Soru {id_}", siklar={"A": "a", "B": "b", "C": "c", "D": "d"},
                anahtar=anahtar)


def ogrenci(ad: str, seviye: str, cevaplar: str, hata: str | None = None) -> OgrenciSonucu:
    """cevaplar: soru sırasıyla harfler, '-' boş demek. Örn. 'AB-D'."""
    return OgrenciSonucu(ad=ad, seviye=seviye, hata=hata,
                         cevaplar={i + 1: (None if c == "-" else c) for i, c in enumerate(cevaplar)})


# Anahtar: 1=A, 2=B, 3=C, 4=D
SORULAR = [soru(1, "A"), soru(2, "B"), soru(3, "C"), soru(4, "D")]

# Elle hesap:           1 2 3 4   doğru  puan
SINIF = [
    ogrenci("G1", "guclu", "ABCD"),  # 4    100
    ogrenci("G2", "guclu", "ABCA"),  # 3     75
    ogrenci("O1", "orta",  "ABDD"),  # 3     75
    ogrenci("Z1", "zayif", "ACDA"),  # 1     25
    ogrenci("Z2", "zayif", "BCCA"),  # 1     25
]


def test_puanlar_ve_ortalama():
    ist = sinav_istatistigi(SORULAR, SINIF)
    assert ist.ogrenci_sayisi == 5
    assert ist.puanlar == {"G1": 100.0, "G2": 75.0, "O1": 75.0, "Z1": 25.0, "Z2": 25.0}
    assert ist.ortalama == 60.0  # (100 + 75 + 75 + 25 + 25) / 5


def test_guven_araligi_ve_gecme_orani():
    # Sapmalar 40, 15, 15, -35, -35 → kareler toplamı 4500 → varyans 4500/4 = 1125
    # → s = 33,541; standart hata = s/√5 = 15,0; t(4) = 2,776 → yarı genişlik 41,64
    # → 60 ± 41,64 = [18,36 ; 101,64] → aşağı/yukarı yuvarla, 0-100'e kırp → (18, 100)
    ist = sinav_istatistigi(SORULAR, SINIF)
    assert ist.aralik == (18, 100)
    assert ist.gecme_orani == 0.6  # 50 ve üstü: G1, G2, O1 → 3/5


def test_gecme_notu_degisirse_oran_degisir():
    assert sinav_istatistigi(SORULAR, SINIF, gecme_notu=80).gecme_orani == 0.2  # yalnız G1
    assert sinav_istatistigi(SORULAR, SINIF, gecme_notu=25).gecme_orani == 1.0  # sınır dahil


@pytest.mark.parametrize("soru_id, p, d, dagilim", [
    # p = doğru yapan / 5 ; D = p(güçlü) − p(zayıf)
    (1, 0.8, 0.5, {"A": 4, "B": 1, "C": 0, "D": 0}),  # güçlü 2/2, zayıf 1/2
    (2, 0.6, 1.0, {"A": 0, "B": 3, "C": 2, "D": 0}),  # güçlü 2/2, zayıf 0/2
    (3, 0.6, 0.5, {"A": 0, "B": 0, "C": 3, "D": 2}),  # güçlü 2/2, zayıf 1/2
    (4, 0.4, 0.5, {"A": 3, "B": 0, "C": 0, "D": 2}),  # güçlü 1/2, zayıf 0/2
])
def test_zorluk_ayirt_edicilik_ve_sik_dagilimi(soru_id, p, d, dagilim):
    s = sinav_istatistigi(SORULAR, SINIF).sorular[soru_id]
    assert s.zorluk_p == p
    assert s.ayirt_edicilik_d == d
    assert s.sik_dagilimi == dagilim | {BOS: 0}
    assert sum(s.sik_dagilimi.values()) == 5  # her öğrenci tam bir kez sayılır


def test_olu_celdirici_sinyali():
    # Soru 1'de C ve D hiç seçilmedi; anahtar (A) ölü çeldirici sayılmaz.
    s = sinav_istatistigi(SORULAR, SINIF).sorular[1]
    olu = [b for b in s.sinyaller if b.sebep == "olu_celdirici"]
    assert len(olu) == 1
    assert "C, D" in olu[0].aciklama


def test_negatif_ayirt_edicilik():
    # Güçlüler yanlış (0/2), zayıflar doğru (2/2) → D = 0 − 1 = −1
    sinif = [ogrenci("G1", "guclu", "B"), ogrenci("G2", "guclu", "B"),
             ogrenci("Z1", "zayif", "A"), ogrenci("Z2", "zayif", "A")]
    s = soru_istatistigi(soru(1, "A"), sinif)
    assert s.zorluk_p == 0.5
    assert s.ayirt_edicilik_d == -1.0
    sebepler = {b.sebep for b in s.sinyaller}
    assert "negatif_ayirt_edicilik" in sebepler
    assert "iki_cevapli" in sebepler  # güçlülerin 2/2'si aynı yanlış şıkta


def test_bos_ve_gecersiz_cevap_yanlis_sayilir():
    # '-' boş; 'E' şıklarda yok. İkisi de yanlış ve "bos" hanesine yazılır.
    sinif = [ogrenci("O1", "orta", "A"), ogrenci("O2", "orta", "-"), ogrenci("O3", "orta", "E"),
             ogrenci("O4", "orta", "A")]
    s = soru_istatistigi(soru(1, "A"), sinif)
    assert s.zorluk_p == 0.5
    assert s.sik_dagilimi == {"A": 2, "B": 0, "C": 0, "D": 0, BOS: 2}
    assert sinav_istatistigi([soru(1, "A")], sinif).ortalama == 50.0


def test_hata_alan_ogrenci_hesaba_girmez():
    sinif = SINIF + [ogrenci("X", "zayif", "----", hata="LLM cevap vermedi")]
    ist = sinav_istatistigi(SORULAR, sinif)
    assert ist.ogrenci_sayisi == 5
    assert "X" not in ist.puanlar
    assert ist.ortalama == 60.0
    assert ist.sorular[1].sik_dagilimi[BOS] == 0


def test_guclu_ya_da_zayif_yoksa_d_yok():
    sinif = [ogrenci("O1", "orta", "A"), ogrenci("G1", "guclu", "A")]
    assert soru_istatistigi(soru(1, "A"), sinif).ayirt_edicilik_d is None


def test_tek_ogrencide_aralik_ortalamaya_esit():
    ist = sinav_istatistigi(SORULAR, [ogrenci("G1", "guclu", "ABCA")])
    assert ist.ortalama == 75.0
    assert ist.aralik == (75, 75)


def test_herkes_ayni_puani_alirsa_aralik_tek_nokta():
    sinif = [ogrenci(f"O{i}", "orta", "ABAA") for i in range(6)]  # hepsi 2/4 = 50
    ist = sinav_istatistigi(SORULAR, sinif)
    assert ist.ortalama == 50.0
    assert ist.aralik == (50, 50)  # standart sapma 0
    assert ist.gecme_orani == 1.0


def test_sonuc_ogrenci_sirasindan_bagimsiz():
    a = sinav_istatistigi(SORULAR, SINIF)
    b = sinav_istatistigi(SORULAR, list(reversed(SINIF)))
    assert (a.ortalama, a.aralik, a.gecme_orani) == (b.ortalama, b.aralik, b.gecme_orani)
    assert a.sorular[4].sik_dagilimi == b.sorular[4].sik_dagilimi
