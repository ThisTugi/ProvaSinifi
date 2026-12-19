"""Gerçek LLM ile bir çalışma yapıp tekrar oynatma kaydı olarak yazar.

    python -m scripts.kaydet                       # demo sınavı, 4 öğrenci, ad "demo"
    python -m scripts.kaydet --ad demo10 --mevcut 10 --sinav yol/sinav.json

Kayıt backend/app/veri/kayitlar/<ad>.json'a yazılır (KAYIT_KLASORU ile değişir); repoya girer.
Oynatma: POST /api/kayitlar/<ad>/oynat?hiz=2 → normal akış ve rapor uç noktaları.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

from app.api import VARSAYILAN_ORNEK, SinavIstegi
from app.basogretmen import Basogretmen
from app.kayitlar import Kaydedici, ad_gecerli
from app.llm import LLMIstemcisi


async def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.WARNING, format="  %(message)s")
    p = argparse.ArgumentParser(description="Gerçek çalışmayı kaydet")
    p.add_argument("--ad", default="demo")
    p.add_argument("--sinav", help="Sınav JSON'u (varsayılan demo sınavı)")
    p.add_argument("--mevcut", type=int, default=4)
    arg = p.parse_args(argv)
    if not ad_gecerli(arg.ad):
        print("Ad yalnız küçük harf, rakam, - ve _ olmalı.")
        return 2
    sinav = SinavIstegi.model_validate(json.loads(Path(arg.sinav or VARSAYILAN_ORNEK).read_text(encoding="utf-8")))
    c = LLMIstemcisi()
    if not c.a.llm_ayarli:
        print("LLM ayarlı değil (.env).")
        return 2

    async def yazdir(o):
        if o.get("tip") in ("karar", "duzeltildi", "hata"):
            print(f"  {o.get('tip')}: {str(o.get('metin') or o.get('aciklama') or o.get('mesaj') or '')[:120]}")

    k = Kaydedici(yazdir)
    try:
        rapor = await Basogretmen(sinav_id="kayit", sorular=sinav.sorular, llm=c, yayinci=k,
                                  mevcut=arg.mevcut).calistir()
    finally:
        await c.kapat()
    yol = k.yaz(arg.ad, sinav.baslik, sinav.sorular, rapor.model_dump(mode="json"))
    print(f"Kaydedildi: {yol} ({len(k.olaylar)} olay, {k.olaylar[-1]['t']:.0f} sn)")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
