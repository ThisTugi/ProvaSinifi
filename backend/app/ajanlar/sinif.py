"""Sınıf simülasyonu: tek şablon × N öğrenci, her öğrenci tüm sınavı tek çağrıda çözer.

Seviye dağılımı oranla: %20 güçlü, %30 zayıf, kalan orta; uçlarda en az 2 kişi (ayırt edicilik
D = p(güçlü) − p(zayıf) için). Aynı modelin kopyaları aynı cevabı vermesin diye her öğrenciye
seviyesine ek olarak farklı bir çalışma alışkanlığı verilir ve sıcaklık yüksek tutulur.
"""
from __future__ import annotations

import asyncio

from pydantic import BaseModel

from ..llm import LLMHatasi, LLMIstemcisi
from ..modeller import OgrenciSonucu, Seviye, Soru
from .ortak import Yayinci, gecerli_sik, kisalt, yayinla

EN_AZ_MEVCUT, EN_COK_MEVCUT, VARSAYILAN_MEVCUT = 4, 20, 10

SEVIYE_TARIFI: dict[str, str] = {
    "guclu": "Konuya hakim, çalışkan bir öğrencisin. Çoğu soruyu doğru yaparsın ama insansın: "
             "çok adımlı işlemlerde nadiren dikkatsizlik yapabilirsin.",
    "orta": "Temel kavramları bilirsin ama derin değil. Çok adımlı, yorum gerektiren ya da "
            "ayrıntı isteyen sorularda yanılırsın; emin olmadığında en tanıdık görünen şıkka kayarsın.",
    "zayif": "Konuyu yüzeysel biliyorsun, çok çalışmadın. Birçok soruda emin değilsin; tanıdık kelimeye, "
             "uzun ya da 'mantıklı görünen' şıkka yönelirsin. Kolay sorulardan bazılarını yine de bilirsin. Boş bırakmazsın.",
}
ALISKANLIKLAR = [
    "Soruyu hızlı okursun.", "İşlemleri kafadan yaparsın.", "Ezberci çalışırsın, tanımları iyi bilirsin.",
    "Şıkları elemeyi seversin.", "İlk aklına geleni işaretlersin.", "Her şıkkı tek tek kontrol edersin.",
    "Sınav kaygın var, kolay soruda bile şüpheye düşersin.", "Formül ezberlersin ama nerede kullanılacağını karıştırırsın.",
]


def seviye_dagilimi(mevcut: int) -> list[Seviye]:
    if not EN_AZ_MEVCUT <= mevcut <= EN_COK_MEVCUT:
        raise ValueError(f"Sınıf mevcudu {EN_AZ_MEVCUT}–{EN_COK_MEVCUT} arası olmalı")
    guclu = max(2, round(mevcut * 0.2))
    zayif = max(2, round(mevcut * 0.3))
    orta = mevcut - guclu - zayif
    return ["guclu"] * guclu + ["orta"] * orta + ["zayif"] * zayif


def ogrenci_listesi(mevcut: int = VARSAYILAN_MEVCUT) -> list[dict]:
    """`basladi` olayındaki sınıf öğrencileri: [{ad, rol, seviye}]."""
    return [{"ad": f"Ogrenci-{i + 1}", "rol": "sinif", "seviye": s} for i, s in enumerate(seviye_dagilimi(mevcut))]


class OgrenciCevabi(BaseModel):
    soru: int
    cevap: str
    gerekce: str = ""


class SinavCevabi(BaseModel):
    cevaplar: list[OgrenciCevabi]


async def ogrenci_coz(ad: str, seviye: Seviye, sira: int, sorular: list[Soru],
                      llm: LLMIstemcisi, yayinci: Yayinci = None) -> OgrenciSonucu:
    sistem = (f"Sen bir sınıftaki öğrencisin ({ad}). {SEVIYE_TARIFI[seviye]} "
              f"{ALISKANLIKLAR[sira % len(ALISKANLIKLAR)]}\n"
              "Sınavı bu öğrenci gibi çöz: kendi seviyenin üstünde performans gösterme. "
              "Her soru için tek bir şık harfi ve çok kısa (en çok 1 cümle) gerekçe ver.")
    metin = "\n\n".join(s.ogrenci_metni() for s in sorular)
    try:
        c = await llm.json_cagir(sistem, metin, SinavCevabi, sinif="ucuz", sicaklik=0.9)
    except LLMHatasi as e:
        await yayinla(yayinci, {"tip": "hata", "mesaj": f"{ad} cevap veremedi: {str(e)[:160]}", "son": False})
        return OgrenciSonucu(ad=ad, seviye=seviye, cevaplar={s.id: None for s in sorular}, hata=str(e)[:200])

    gelen = {c_.soru: c_ for c_ in c.cevaplar}
    cevaplar: dict[int, str | None] = {}
    gerekceler: dict[int, str] = {}
    for s in sorular:
        oc = gelen.get(s.id)
        cevaplar[s.id] = gecerli_sik(oc.cevap, s.siklar) if oc else None
        if oc and oc.gerekce:
            gerekceler[s.id] = kisalt(oc.gerekce, 160)
        await yayinla(yayinci, {"tip": "ogrenci_cevapladi", "ogrenci": ad, "soru": s.id,
                                "cevap": cevaplar[s.id], "gerekce": gerekceler.get(s.id, "")})
    return OgrenciSonucu(ad=ad, seviye=seviye, cevaplar=cevaplar, gerekceler=gerekceler)


async def sinifi_calistir(sorular: list[Soru], llm: LLMIstemcisi, mevcut: int = VARSAYILAN_MEVCUT,
                          yayinci: Yayinci = None) -> list[OgrenciSonucu]:
    """Tüm sınıf paralel (LLM istemcisinin paralel sınırı içinde). Hata alan öğrenci `hata` ile döner."""
    liste = ogrenci_listesi(mevcut)
    return list(await asyncio.gather(*[
        ogrenci_coz(o["ad"], o["seviye"], i, sorular, llm, yayinci) for i, o in enumerate(liste)
    ]))
