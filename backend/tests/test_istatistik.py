import pytest

from app.istatistik import sinav_istatistigi, soru_istatistigi
from app.modeller import OgrenciSonucu, Soru

S1 = Soru(id=1, metin="a", siklar={"A": "1", "B": "2", "C": "3", "D": "4"}, anahtar="A")
S2 = Soru(id=2, metin="b", siklar={"A": "1", "B": "2", "C": "3", "D": "4"}, anahtar="B")


def ogr(ad, seviye, c1, c2, hata=None):
    return OgrenciSonucu(ad=ad, seviye=seviye, cevaplar={1: c1, 2: c2}, hata=hata)


SINIF = [
    ogr("g1", "guclu", "A", "B"), ogr("g2", "guclu", "A", "C"),
    ogr("o1", "orta", "A", "B"), ogr("o2", "orta", "B", None),
    ogr("z1", "zayif", "B", "B"), ogr("z2", "zayif", "C", "B"),
    ogr("x", "orta", None, None, hata="429"),
]


def test_puan_ortalama_aralik_gecme():
    ist = sinav_istatistigi([S1, S2], SINIF)
    assert ist.ogrenci_sayisi == 6  # hatalı öğrenci hariç
    assert ist.puanlar == {"g1": 100.0, "g2": 50.0, "o1": 100.0, "o2": 0.0, "z1": 50.0, "z2": 50.0}
    assert ist.ortalama == pytest.approx(58.3, abs=0.05)
    # sd = 37.64, t(5) = 2.571 → yarı genişlik 39.5 → [18, 98]
    assert ist.aralik == (18, 98)
    assert ist.gecme_orani == pytest.approx(5 / 6, abs=0.01)


def test_zorluk_ve_ayirt_edicilik():
    s1 = soru_istatistigi(S1, SINIF)
    assert s1.zorluk_p == 0.5  # 3/6
    assert s1.ayirt_edicilik_d == 1.0  # güçlü 2/2, zayıf 0/2
    assert s1.sik_dagilimi == {"A": 3, "B": 2, "C": 1, "D": 0, "bos": 0}
    assert [b.sebep for b in s1.sinyaller] == ["olu_celdirici"]

    s2 = soru_istatistigi(S2, SINIF)
    assert s2.zorluk_p == pytest.approx(0.67, abs=0.01)  # 4/6
    assert s2.ayirt_edicilik_d == -0.5  # güçlü 1/2, zayıf 2/2
    assert s2.sik_dagilimi["bos"] == 1
    sebepler = [b.sebep for b in s2.sinyaller]
    assert "negatif_ayirt_edicilik" in sebepler
    assert "iki_cevapli" in sebepler  # güçlülerin yarısı C'ye gitti


def test_bos_sinif_cokmez():
    ist = sinav_istatistigi([S1], [])
    assert ist.ortalama == 0 and ist.aralik == (0, 0) and ist.sorular[1].ayirt_edicilik_d is None
