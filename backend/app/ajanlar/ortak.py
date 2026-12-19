"""Agent'ların ortak yardımcıları."""
from __future__ import annotations

import re
from typing import Any, Awaitable, Callable

# SSE için olay yayıncısı: API.md'deki olay sözlüğünü alır. None ise olay gönderilmez.
Yayinci = Callable[[dict[str, Any]], Awaitable[None]] | None


async def yayinla(yayinci: Yayinci, olay: dict[str, Any]) -> None:
    if yayinci is not None:
        await yayinci(olay)


def kisalt(metin: str, n: int = 240) -> str:
    metin = " ".join((metin or "").split())
    return metin if len(metin) <= n else metin[: n - 1] + "…"


def gecerli_sik(cevap: str | None, siklar: dict[str, str]) -> str | None:
    """Modelin yazdığı cevabı şık harfine indirger ('B)', 'b', 'Şık B' → 'B'); geçersizse None."""
    if not cevap:
        return None
    c = cevap.strip().upper()
    if c in siklar:
        return c
    # Yalnız tek başına duran harf: "CEVAP: B" içinde C değil B.
    for harf in re.findall(r"(?<![A-ZÇĞİÖŞÜ])[A-Z](?![A-ZÇĞİÖŞÜ])", c):
        if harf in siklar:
            return harf
    return None
