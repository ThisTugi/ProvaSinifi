"""Hata avcıları kaydı. Yeni avcı = AVCILAR'a tek girdi (ör. Acele zaman kalırsa).

Başöğretmen `avcilari_calistir(soru, avcilar=[...])` ile hangi avcının hangi soruda
çalışacağını seçer; ilk turda hepsi, tekrar testte yalnız ilgili olanlar.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Awaitable, Callable

from ..llm import LLMHatasi, LLMIstemcisi
from ..modeller import AvciSonucu, Soru
from .karsit import karsit
from .mal import mal
from .ortak import Yayinci, yayinla
from .zeki import zeki


@dataclass(frozen=True)
class Avci:
    ad: str
    gorunen_ad: str
    avladigi: tuple[str, ...]
    model: str
    calistir: Callable[[Soru, LLMIstemcisi, Yayinci], Awaitable[AvciSonucu]]
    aciklama: str


AVCILAR: dict[str, Avci] = {
    "Zeki": Avci("Zeki", "Zeki", ("yanlis_anahtar",), "guclu", zeki,
                 "Çözer, hesapları sympy ile doğrular."),
    "Karsit": Avci("Karsit", "Karşıt", ("iki_cevapli", "belirsiz", "yanlis_anahtar"), "guclu", karsit,
                   "Çözmez; ikinci doğruyu ve belirsizliği arar."),
    "Mal": Avci("Mal", "Mal", ("ipucu_veriyor",), "ucuz", mal,
                "Konuyu bilmez; yüzeysel ipucuyla tahmin eder."),
}


def avci_listesi(adlar: list[str] | None = None) -> list[dict]:
    """`basladi` olayındaki avcılar: [{ad, rol}]."""
    return [{"ad": AVCILAR[a].ad, "rol": "avci"} for a in (adlar or list(AVCILAR))]


async def avcilari_calistir(soru: Soru, llm: LLMIstemcisi, avcilar: list[str] | None = None,
                            yayinci: Yayinci = None) -> list[AvciSonucu]:
    """Seçilen avcıları bu soruda paralel çalıştırır. Hata alan avcı atlanır, `hata` olayı gider."""
    adlar = avcilar or list(AVCILAR)
    bilinmeyen = [a for a in adlar if a not in AVCILAR]
    if bilinmeyen:
        raise ValueError(f"Bilinmeyen avcı: {', '.join(bilinmeyen)}")
    sonuclar = await asyncio.gather(*[AVCILAR[a].calistir(soru, llm, yayinci) for a in adlar],
                                    return_exceptions=True)
    tamam: list[AvciSonucu] = []
    for ad, s in zip(adlar, sonuclar):
        if isinstance(s, AvciSonucu):
            tamam.append(s)
        elif isinstance(s, (LLMHatasi, ValueError)):
            await yayinla(yayinci, {"tip": "hata", "mesaj": f"{ad}, soru {soru.id}: {str(s)[:200]}", "son": False})
        else:
            raise s
    return tamam
