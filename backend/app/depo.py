"""Bellek içi depo: sınavlar ve çalışmalar (olay günlüğü + rapor).

Canlı akış bellekte yürür. PostgreSQL açıksa (kalici.py) sınavlar oluşturulunca, çalışmalar bitince
yazılır; bellekte olmayan kayıt (ör. yeniden başlatmadan sonra) veritabanından yüklenir.
Sınırlar aşılınca bellekten en eski kayıt silinir (veritabanındaki kalır).
SSE akışı olay günlüğünü baştan (ya da Last-Event-ID'den) oynatır, sonra yenileri bekler.
"""
from __future__ import annotations

import asyncio
import secrets
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any

from . import kalici
from .modeller import Soru

EN_COK_SINAV = 200
EN_COK_CALISMA = 100


def _kimlik() -> str:
    return secrets.token_urlsafe(9)


@dataclass
class Sinav:
    id: str
    baslik: str
    sorular: list[Soru]
    son_calisma_id: str | None = None


@dataclass
class Calisma:
    id: str
    sinav_id: str
    durum: str = "calisiyor"  # calisiyor | bitti | hata
    olaylar: list[dict[str, Any]] = field(default_factory=list)
    rapor: dict[str, Any] | None = None
    mesaj: str | None = None
    kosul: asyncio.Condition = field(default_factory=asyncio.Condition)
    gorev: asyncio.Task | None = None

    @property
    def bitti_mi(self) -> bool:
        return self.durum != "calisiyor"

    async def olay_ekle(self, olay: dict[str, Any]) -> None:
        async with self.kosul:
            self.olaylar.append(olay)
            self.kosul.notify_all()

    async def kapat(self, durum: str) -> None:
        async with self.kosul:
            self.durum = durum
            self.kosul.notify_all()
        await kalici.calisma_yaz(self.id, self.sinav_id, self.durum, self.olaylar, self.rapor, self.mesaj)


class Depo:
    def __init__(self) -> None:
        self.sinavlar: OrderedDict[str, Sinav] = OrderedDict()
        self.calismalar: OrderedDict[str, Calisma] = OrderedDict()

    def sinav_ekle(self, baslik: str, sorular: list[Soru]) -> Sinav:
        s = Sinav(id=_kimlik(), baslik=baslik, sorular=sorular)
        self.sinavlar[s.id] = s
        while len(self.sinavlar) > EN_COK_SINAV:
            self.sinavlar.popitem(last=False)
        return s

    def calisma_ekle(self, sinav: Sinav) -> Calisma:
        c = Calisma(id=_kimlik(), sinav_id=sinav.id)
        self.calismalar[c.id] = c
        sinav.son_calisma_id = c.id
        # Biten en eski çalışmaları at (süren çalışmaya dokunma).
        for eski_id in list(self.calismalar):
            if len(self.calismalar) <= EN_COK_CALISMA:
                break
            if self.calismalar[eski_id].bitti_mi:
                del self.calismalar[eski_id]
        return c

    async def sinav_olustur(self, baslik: str, sorular: list[Soru]) -> Sinav:
        s = self.sinav_ekle(baslik, sorular)
        await kalici.sinav_yaz(s.id, s.baslik, [q.model_dump() for q in s.sorular])
        return s

    async def sinav_bul(self, sinav_id: str) -> Sinav | None:
        s = self.sinavlar.get(sinav_id)
        if s is not None or not kalici.acik_mi():
            return s
        v = await kalici.sinav_oku(sinav_id)
        if v is None:
            return None
        s = Sinav(id=v["id"], baslik=v["baslik"], sorular=[Soru.model_validate(q) for q in v["sorular"]],
                  son_calisma_id=v["son_calisma_id"])
        self.sinavlar.setdefault(s.id, s)
        return self.sinavlar[s.id]

    async def calisma_bul(self, calisma_id: str) -> Calisma | None:
        c = self.calismalar.get(calisma_id)
        if c is not None or not kalici.acik_mi():
            return c
        v = await kalici.calisma_oku(calisma_id)
        if v is None:
            return None
        c = Calisma(id=v["id"], sinav_id=v["sinav_id"], durum=v["durum"], olaylar=v["olaylar"],
                    rapor=v["rapor"], mesaj=v["mesaj"])
        self.calismalar.setdefault(c.id, c)
        return self.calismalar[c.id]

    def suren_sayisi(self) -> int:
        return sum(1 for c in self.calismalar.values() if not c.bitti_mi)


depo = Depo()
