"""Sınav istatistikleri: tamamen kod, LLM yok.

- Öğrenci puanı: doğru / soru sayısı × 100 (boş = yanlış). Hata alan öğrenci hesaba girmez.
- Ortalama ve %95 güven aralığı (t dağılımı), geçme oranı.
- Soru zorluğu p: doğru yapan oranı.
- Ayırt edicilik D = p(güçlü) − p(zayıf) (simülasyondaki seviye etiketleriyle).
- Şık dağılımı, güçlülerin dağılımı, ölü çeldirici, negatif ayırt edicilik sinyalleri.
"""
from __future__ import annotations

import math
import statistics

from pydantic import BaseModel

from .modeller import Bulgu, OgrenciSonucu, Soru

# %95 iki yönlü t kritik değerleri (serbestlik derecesi 1–20); üstü için 2.0.
_T95 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
        2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086]
BOS = "bos"


class SoruIstatistigi(BaseModel):
    id: int
    zorluk_p: float
    ayirt_edicilik_d: float | None
    sik_dagilimi: dict[str, int]
    guclu_dagilimi: dict[str, int]
    sinyaller: list[Bulgu]


class SinavIstatistigi(BaseModel):
    ogrenci_sayisi: int
    puanlar: dict[str, float]
    ortalama: float
    aralik: tuple[int, int]
    gecme_orani: float
    sorular: dict[int, SoruIstatistigi]


def _t(df: int) -> float:
    return _T95[df - 1] if 1 <= df <= len(_T95) else 2.0


def _oran(degerler: list[bool]) -> float | None:
    return sum(degerler) / len(degerler) if degerler else None


def soru_istatistigi(soru: Soru, ogrenciler: list[OgrenciSonucu]) -> SoruIstatistigi:
    gecerli = [o for o in ogrenciler if o.hata is None]
    dagilim = {k: 0 for k in soru.siklar} | {BOS: 0}
    guclu_dagilim = {k: 0 for k in soru.siklar} | {BOS: 0}
    for o in gecerli:
        c = o.cevaplar.get(soru.id)
        dagilim[c if c in soru.siklar else BOS] += 1
        if o.seviye == "guclu":
            guclu_dagilim[c if c in soru.siklar else BOS] += 1
    dogru = lambda o: o.cevaplar.get(soru.id) == soru.anahtar  # noqa: E731
    p = _oran([dogru(o) for o in gecerli]) or 0.0
    p_guclu = _oran([dogru(o) for o in gecerli if o.seviye == "guclu"])
    p_zayif = _oran([dogru(o) for o in gecerli if o.seviye == "zayif"])
    d = round(p_guclu - p_zayif, 2) if p_guclu is not None and p_zayif is not None else None

    sinyaller: list[Bulgu] = []
    if d is not None and d < 0:
        sinyaller.append(Bulgu(kim="Istatistik", sebep="negatif_ayirt_edicilik",
                               aciklama=f"Zayıflar güçlülerden çok doğru yaptı (D = {d:+.2f})."))
    olu = [k for k in soru.siklar if k != soru.anahtar and dagilim[k] == 0]
    if olu and gecerli:
        sinyaller.append(Bulgu(kim="Istatistik", sebep="olu_celdirici",
                               aciklama=f"Hiç seçilmeyen şık: {', '.join(olu)}."))
    guclu_sayisi = sum(guclu_dagilim.values())
    if guclu_sayisi >= 2:
        yanlis = {k: v for k, v in guclu_dagilim.items() if k not in (soru.anahtar, BOS) and v > 0}
        if yanlis:
            en_cok = max(yanlis, key=yanlis.get)
            if yanlis[en_cok] / guclu_sayisi >= 0.5:
                sinyaller.append(Bulgu(kim="Istatistik", sebep="iki_cevapli",
                                       aciklama=f"Güçlü öğrencilerin {yanlis[en_cok]}/{guclu_sayisi}'i {en_cok} şıkkını seçti (anahtar {soru.anahtar})."))
    return SoruIstatistigi(id=soru.id, zorluk_p=round(p, 2), ayirt_edicilik_d=d, sik_dagilimi=dagilim,
                           guclu_dagilimi=guclu_dagilim, sinyaller=sinyaller)


def sinav_istatistigi(sorular: list[Soru], ogrenciler: list[OgrenciSonucu],
                      gecme_notu: float = 50.0) -> SinavIstatistigi:
    gecerli = [o for o in ogrenciler if o.hata is None]
    puanlar = {
        o.ad: round(100 * sum(o.cevaplar.get(s.id) == s.anahtar for s in sorular) / len(sorular), 1)
        for o in gecerli
    } if sorular else {}
    degerler = list(puanlar.values())
    if degerler:
        ort = statistics.fmean(degerler)
        if len(degerler) > 1:
            yari = _t(len(degerler) - 1) * statistics.stdev(degerler) / math.sqrt(len(degerler))
        else:
            yari = 0.0
        aralik = (max(0, math.floor(ort - yari)), min(100, math.ceil(ort + yari)))
        gecme = sum(v >= gecme_notu for v in degerler) / len(degerler)
    else:
        ort, aralik, gecme = 0.0, (0, 0), 0.0
    return SinavIstatistigi(
        ogrenci_sayisi=len(gecerli), puanlar=puanlar, ortalama=round(ort, 1), aralik=aralik,
        gecme_orani=round(gecme, 2), sorular={s.id: soru_istatistigi(s, ogrenciler) for s in sorular},
    )
