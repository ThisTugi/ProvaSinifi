"""API.md'deki uç noktalar. Tüm yollar /api altında (main.py)."""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any, AsyncIterator, Literal

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, field_validator, model_validator

from . import kayitlar
from . import llm as llm_modulu
from .ajanlar.kayit import AVCILAR
from .ajanlar.sinif import EN_AZ_MEVCUT, EN_COK_MEVCUT, VARSAYILAN_MEVCUT
from .basogretmen import Basogretmen
from .config import ayarlar
from .depo import Calisma, Sinav, depo
from .llm import LLMHatasi
from .modeller import Soru

log = logging.getLogger("prova.api")
router = APIRouter()

CANLI_TUTMA_SN = 15.0
VARSAYILAN_ORNEK = Path(__file__).parent / "veri" / "ornek_sinav.json"


# ---------- istek modelleri ----------

class SinavIstegi(BaseModel):
    baslik: str = Field(default="", max_length=200)
    sorular: list[Soru] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def _tekil(self) -> "SinavIstegi":
        if len({s.id for s in self.sorular}) != len(self.sorular):
            raise ValueError("Soru id'leri tekil olmalı")
        return self


class CalistirIstegi(BaseModel):
    hedef_ortalama: tuple[float, float] | None = None
    sinif_mevcudu: int = Field(default=VARSAYILAN_MEVCUT, ge=EN_AZ_MEVCUT, le=EN_COK_MEVCUT)
    avcilar: list[Literal["Zeki", "Karsit", "Mal"]] | None = Field(default=None, min_length=1)

    @field_validator("hedef_ortalama")
    @classmethod
    def _hedef(cls, v):
        if v is not None and not (0 <= v[0] <= v[1] <= 100):
            raise ValueError("hedef_ortalama [alt, üst] ve 0–100 arası olmalı")
        return v

    @field_validator("avcilar")
    @classmethod
    def _avcilar(cls, v):
        return list(dict.fromkeys(v)) if v else v


# ---------- yardımcılar ----------

async def _sinav_al(sinav_id: str) -> Sinav:
    s = await depo.sinav_bul(sinav_id)
    if s is None:
        raise HTTPException(404, "Sınav bulunamadı")
    return s


async def _calisma_al(calisma_id: str) -> Calisma:
    c = await depo.calisma_bul(calisma_id)
    if c is None:
        raise HTTPException(404, "Çalışma bulunamadı")
    return c


def _guvenli_mesaj(e: BaseException) -> str:
    if isinstance(e, (LLMHatasi, ValueError)):
        return str(e)[:300]
    return "Beklenmeyen bir hata oluştu."


async def _calistir(calisma: Calisma, sinav: Sinav, istek: CalistirIstegi) -> None:
    try:
        kaydedici = kayitlar.Kaydedici(calisma.olay_ekle)
        rapor = await Basogretmen(
            sinav_id=sinav.id, sorular=sinav.sorular, llm=llm_modulu.istemci(), yayinci=kaydedici,
            mevcut=istek.sinif_mevcudu, avcilar=istek.avcilar, hedef_ortalama=istek.hedef_ortalama,
        ).calistir()
        calisma.rapor = rapor.model_dump(mode="json")
        ad = ayarlar().otomatik_kayit_adi
        if ad:
            try:
                kaydedici.yaz(ad, sinav.baslik, sinav.sorular, calisma.rapor)
            except (OSError, ValueError) as e:
                log.warning("Çalışma kaydedilemedi: %s", e)
        await calisma.olay_ekle({"tip": "bitti", "rapor_url": f"/api/calisma/{calisma.id}/rapor"})
        await calisma.kapat("bitti")
    except asyncio.CancelledError:
        calisma.mesaj = "Çalışma iptal edildi."
        await calisma.olay_ekle({"tip": "hata", "mesaj": calisma.mesaj, "son": True})
        await calisma.kapat("hata")
        raise
    except Exception as e:  # akış her durumda kapanmalı
        log.exception("Çalışma %s başarısız", calisma.id)
        calisma.mesaj = _guvenli_mesaj(e)
        await calisma.olay_ekle({"tip": "hata", "mesaj": calisma.mesaj, "son": True})
        await calisma.kapat("hata")


def _sse(sira: int, olay: dict[str, Any]) -> str:
    return f"id: {sira}\ndata: {json.dumps(olay, ensure_ascii=False)}\n\n"


async def _olay_akisi(calisma: Calisma, baslangic: int) -> AsyncIterator[str]:
    i = baslangic
    yield "retry: 3000\n\n"
    while True:
        if i < len(calisma.olaylar):
            for j in range(i, len(calisma.olaylar)):
                yield _sse(j, calisma.olaylar[j])
            i = len(calisma.olaylar)
            continue
        if calisma.bitti_mi:
            return
        zaman_asimi = False
        async with calisma.kosul:
            if i >= len(calisma.olaylar) and not calisma.bitti_mi:
                try:
                    await asyncio.wait_for(calisma.kosul.wait(), CANLI_TUTMA_SN)
                except asyncio.TimeoutError:
                    zaman_asimi = True
        if zaman_asimi:
            yield ": canli\n\n"


# ---------- uç noktalar ----------

@router.get("/ornek-sinav")
def ornek_sinav() -> dict:
    yol = Path(ayarlar().ornek_sinav_yolu) if ayarlar().ornek_sinav_yolu else VARSAYILAN_ORNEK
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
        return SinavIstegi.model_validate(veri).model_dump()
    except (OSError, ValueError) as e:
        log.error("Örnek sınav okunamadı: %s", e)
        raise HTTPException(500, "Örnek sınav okunamadı")


@router.post("/sinav")
async def sinav_olustur(istek: SinavIstegi) -> dict:
    s = await depo.sinav_olustur(istek.baslik, istek.sorular)
    return {"sinav_id": s.id}


@router.get("/sinav/{sinav_id}")
async def sinav_getir(sinav_id: str) -> dict:
    s = await _sinav_al(sinav_id)
    son = await depo.calisma_bul(s.son_calisma_id) if s.son_calisma_id else None
    return {"sinav_id": s.id, "baslik": s.baslik, "sorular": [q.model_dump() for q in s.sorular],
            "son_calisma_id": s.son_calisma_id, "son_rapor": son.rapor if son else None}


@router.post("/sinav/{sinav_id}/calistir")
async def calistir(sinav_id: str, istek: CalistirIstegi | None = None) -> dict:
    s = await _sinav_al(sinav_id)
    istek = istek or CalistirIstegi()
    if not llm_modulu.istemci().a.llm_ayarli:
        raise HTTPException(503, "LLM ayarlı değil (LLM_API_KEY / LLM_MODEL_GUCLU).")
    if depo.suren_sayisi() >= ayarlar().es_zamanli_calisma:
        raise HTTPException(429, "Şu an çok fazla çalışma var, biraz sonra tekrar deneyin.")
    c = depo.calisma_ekle(s)
    c.gorev = asyncio.create_task(_calistir(c, s, istek))
    return {"calisma_id": c.id}


@router.get("/calisma/{calisma_id}/akis")
async def akis(calisma_id: str, request: Request,
               last_event_id: str | None = Header(default=None)) -> StreamingResponse:
    c = await _calisma_al(calisma_id)
    try:
        baslangic = int(last_event_id) + 1 if last_event_id is not None else 0
    except ValueError:
        baslangic = 0
    return StreamingResponse(
        _olay_akisi(c, max(0, baslangic)), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


@router.get("/calisma/{calisma_id}/rapor")
async def rapor(calisma_id: str):
    c = await _calisma_al(calisma_id)
    if c.durum == "calisiyor":
        return JSONResponse({"durum": "calisiyor"}, status_code=202)
    if c.durum == "hata":
        return {"durum": "hata", "mesaj": c.mesaj}
    return c.rapor


# ---------- kayıtlar (tekrar oynatma, LLM çağrısı yok) ----------

@router.get("/kayitlar")
def kayit_listesi() -> list[dict]:
    return kayitlar.listele()


@router.post("/kayitlar/{ad}/oynat")
async def kayit_oynat(ad: str, hiz: float = 1.0) -> dict:
    """Kayıtlı bir çalışmayı yeni bir sınav + çalışma olarak oynatır; akış ve rapor normal uç noktalardan."""
    if not (0.25 <= hiz <= 20):
        raise HTTPException(422, "hiz 0.25–20 arası olmalı")
    try:
        kayit = kayitlar.yukle(ad)
    except (OSError, ValueError):
        kayit = None
    if kayit is None:
        raise HTTPException(404, "Kayıt bulunamadı")
    s = await depo.sinav_olustur(kayit.get("baslik", ""), kayit["sorular"])
    c = depo.calisma_ekle(s)
    c.gorev = asyncio.create_task(kayitlar.oynat(c, kayit, s.id, hiz))
    return {"sinav_id": s.id, "calisma_id": c.id, "tekrar_oynatma": True}
