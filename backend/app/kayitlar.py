"""Çalışma kaydı ve tekrar oynatma (LLM kotası harcamadan demo).

Kayıt dosyası (JSON): {"ad", "baslik", "sorular", "olaylar": [{"t": sn, "olay": {...}}], "rapor", "kaydedildi", "modeller"}
- `t`: olayın çalışma başından itibaren saniyesi; tekrar oynatma aynı aralıklarla (hiz katsayısıyla) yayar.
- Oynatılan akışın `basladi` olayına `tekrar_oynatma: true` eklenir; frontend "kayıttan" rozeti gösterebilir.
"""
from __future__ import annotations

import asyncio
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable

from .config import ayarlar
from .depo import Calisma
from .modeller import Soru

VARSAYILAN_KLASOR = Path(__file__).parent / "veri" / "kayitlar"
EN_UZUN_BEKLEME_SN = 20.0  # tek iki olay arası en çok bu kadar beklenir (429 beklemeleri demoda sıkmasın)
AD_DESENI = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def klasor() -> Path:
    a = ayarlar()
    return Path(a.kayit_klasoru) if a.kayit_klasoru else VARSAYILAN_KLASOR


def ad_gecerli(ad: str) -> bool:
    return bool(AD_DESENI.match(ad))


class Kaydedici:
    """Bir yayıncıyı sarar: olayları zaman damgasıyla biriktirir, sonra dosyaya yazar."""

    def __init__(self, yayinci: Callable[[dict[str, Any]], Awaitable[None]] | None = None) -> None:
        self._yayinci = yayinci
        self._t0 = time.monotonic()
        self.olaylar: list[dict[str, Any]] = []

    async def __call__(self, olay: dict[str, Any]) -> None:
        self.olaylar.append({"t": round(time.monotonic() - self._t0, 2), "olay": olay})
        if self._yayinci:
            await self._yayinci(olay)

    def yaz(self, ad: str, baslik: str, sorular: list[Soru], rapor: dict[str, Any],
            hedef: Path | None = None) -> Path:
        if not ad_gecerli(ad):
            raise ValueError("Kayıt adı yalnız küçük harf, rakam, - ve _ içermeli")
        a = ayarlar()
        veri = {
            "ad": ad, "baslik": baslik, "sorular": [s.model_dump() for s in sorular],
            "olaylar": self.olaylar, "rapor": rapor,
            "kaydedildi": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "modeller": {"guclu": a.llm_model_guclu, "ucuz": a.llm_model_ucuz or a.llm_model_guclu},
        }
        k = hedef or klasor()
        k.mkdir(parents=True, exist_ok=True)
        yol = k / f"{ad}.json"
        yol.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
        return yol


def listele() -> list[dict[str, Any]]:
    k = klasor()
    if not k.is_dir():
        return []
    sonuc = []
    for yol in sorted(k.glob("*.json")):
        try:
            v = json.loads(yol.read_text(encoding="utf-8"))
            sonuc.append({"ad": yol.stem, "baslik": v.get("baslik", ""), "soru_sayisi": len(v.get("sorular", [])),
                          "sure_sn": v["olaylar"][-1]["t"] if v.get("olaylar") else 0,
                          "kaydedildi": v.get("kaydedildi"), "modeller": v.get("modeller")})
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return sonuc


def yukle(ad: str) -> dict[str, Any] | None:
    if not ad_gecerli(ad):
        return None
    yol = klasor() / f"{ad}.json"
    if not yol.is_file():
        return None
    v = json.loads(yol.read_text(encoding="utf-8"))
    v["sorular"] = [Soru.model_validate(s) for s in v["sorular"]]
    return v


async def oynat(calisma: Calisma, kayit: dict[str, Any], sinav_id: str, hiz: float = 1.0) -> None:
    """Kayıtlı olayları aynı aralıklarla yayar, sonunda kayıtlı raporu bu sınava bağlar."""
    try:
        await _oynat(calisma, kayit, sinav_id, hiz)
    except asyncio.CancelledError:
        raise
    except Exception:  # akış her durumda kapanmalı
        calisma.mesaj = "Kayıt oynatılamadı."
        await calisma.olay_ekle({"tip": "hata", "mesaj": calisma.mesaj, "son": True})
        await calisma.kapat("hata")


async def _oynat(calisma: Calisma, kayit: dict[str, Any], sinav_id: str, hiz: float) -> None:
    onceki = 0.0
    for i, k in enumerate(kayit["olaylar"]):
        olay = dict(k["olay"])
        if olay.get("tip") == "bitti":
            continue  # rapor_url bu çalışmaya göre aşağıda yeniden üretilir
        bekle = min(max(0.0, k["t"] - onceki), EN_UZUN_BEKLEME_SN) / hiz
        onceki = k["t"]
        if bekle > 0:
            await asyncio.sleep(bekle)
        if i == 0 or olay.get("tip") == "basladi":
            olay["tekrar_oynatma"] = True
        await calisma.olay_ekle(olay)
    rapor = dict(kayit["rapor"])
    rapor["sinav_id"] = sinav_id
    rapor["tekrar_oynatma"] = True
    calisma.rapor = rapor
    await calisma.olay_ekle({"tip": "bitti", "rapor_url": f"/api/calisma/{calisma.id}/rapor"})
    await calisma.kapat("bitti")
