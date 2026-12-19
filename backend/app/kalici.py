"""PostgreSQL kalıcılığı: sınavlar ve biten çalışmalar (olay günlüğü + rapor).

Canlı akış bellekte kalır (depo.py); bu katman yalnız şunları yapar:
- Sınav oluşturulunca ve biten her çalışmada satır yazar.
- Bellekte olmayan sınav/çalışma istenince (ör. sunucu yeniden başladıktan sonra) veritabanından yükler.

DATABASE_URL boşsa ya da bağlantı kurulamazsa sessizce devre dışı kalır: demo bellek içi depoyla
çalışmaya devam eder, hata yalnız loglanır. Veritabanı hatası bir çalışmayı asla düşürmez.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

log = logging.getLogger("prova.kalici")

BAGLANTI_ZAMAN_ASIMI_SN = 5.0
SORGU_ZAMAN_ASIMI_SN = 5.0

SEMA = """
CREATE TABLE IF NOT EXISTS sinavlar (
    id              TEXT PRIMARY KEY,
    baslik          TEXT NOT NULL DEFAULT '',
    sorular         JSONB NOT NULL,
    son_calisma_id  TEXT,
    olusturma       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS calismalar (
    id          TEXT PRIMARY KEY,
    sinav_id    TEXT NOT NULL REFERENCES sinavlar(id) ON DELETE CASCADE,
    durum       TEXT NOT NULL,
    olaylar     JSONB NOT NULL,
    rapor       JSONB,
    mesaj       TEXT,
    bitis       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS calismalar_sinav_idx ON calismalar (sinav_id);
"""

_havuz = None  # asyncpg.Pool | None


def acik_mi() -> bool:
    return _havuz is not None


async def baslat(database_url: str) -> None:
    """Havuzu açar ve tabloları kurar. Başarısızsa kalıcılık kapalı kalır."""
    global _havuz
    if not database_url:
        log.info("DATABASE_URL boş: kalıcılık kapalı (bellek içi depo).")
        return
    try:
        import asyncpg

        havuz = await asyncio.wait_for(
            asyncpg.create_pool(database_url, min_size=1, max_size=5, command_timeout=SORGU_ZAMAN_ASIMI_SN),
            BAGLANTI_ZAMAN_ASIMI_SN,
        )
        async with havuz.acquire() as b:
            await b.execute(SEMA)
        _havuz = havuz
        log.info("PostgreSQL bağlı: sınavlar ve çalışmalar kalıcı.")
    except Exception as e:  # bağlantı yoksa demo bellek içi sürer
        log.warning("PostgreSQL'e bağlanılamadı, bellek içi depoyla devam: %s", type(e).__name__)


async def kapat() -> None:
    global _havuz
    if _havuz is not None:
        havuz, _havuz = _havuz, None
        await havuz.close()


async def _calistir(sorgu: str, *args: Any) -> None:
    if _havuz is None:
        return
    try:
        await _havuz.execute(sorgu, *args, timeout=SORGU_ZAMAN_ASIMI_SN)
    except Exception as e:
        log.warning("Veritabanına yazılamadı: %s", e)


async def _satir(sorgu: str, *args: Any):
    if _havuz is None:
        return None
    try:
        return await _havuz.fetchrow(sorgu, *args, timeout=SORGU_ZAMAN_ASIMI_SN)
    except Exception as e:
        log.warning("Veritabanından okunamadı: %s", e)
        return None


def _json(v: Any) -> str | None:
    return None if v is None else json.dumps(v, ensure_ascii=False)


async def sinav_yaz(sinav_id: str, baslik: str, sorular: list[dict[str, Any]]) -> None:
    await _calistir(
        "INSERT INTO sinavlar (id, baslik, sorular) VALUES ($1, $2, $3::jsonb) ON CONFLICT (id) DO NOTHING",
        sinav_id, baslik, _json(sorular),
    )


async def calisma_yaz(calisma_id: str, sinav_id: str, durum: str, olaylar: list[dict[str, Any]],
                      rapor: dict[str, Any] | None, mesaj: str | None) -> None:
    """Biten çalışmayı yazar ve sınavın son çalışmasını günceller."""
    if _havuz is None:
        return
    try:
        async with _havuz.acquire() as b, b.transaction():
            await b.execute(
                """INSERT INTO calismalar (id, sinav_id, durum, olaylar, rapor, mesaj)
                   VALUES ($1, $2, $3, $4::jsonb, $5::jsonb, $6)
                   ON CONFLICT (id) DO UPDATE SET durum = EXCLUDED.durum, olaylar = EXCLUDED.olaylar,
                       rapor = EXCLUDED.rapor, mesaj = EXCLUDED.mesaj, bitis = now()""",
                calisma_id, sinav_id, durum, _json(olaylar), _json(rapor), mesaj,
                timeout=SORGU_ZAMAN_ASIMI_SN,
            )
            await b.execute("UPDATE sinavlar SET son_calisma_id = $2 WHERE id = $1",
                            sinav_id, calisma_id, timeout=SORGU_ZAMAN_ASIMI_SN)
    except Exception as e:
        log.warning("Çalışma veritabanına yazılamadı: %s", e)


async def sinav_oku(sinav_id: str) -> dict[str, Any] | None:
    r = await _satir("SELECT id, baslik, sorular, son_calisma_id FROM sinavlar WHERE id = $1", sinav_id)
    if r is None:
        return None
    return {"id": r["id"], "baslik": r["baslik"], "sorular": json.loads(r["sorular"]),
            "son_calisma_id": r["son_calisma_id"]}


async def calisma_oku(calisma_id: str) -> dict[str, Any] | None:
    r = await _satir("SELECT id, sinav_id, durum, olaylar, rapor, mesaj FROM calismalar WHERE id = $1", calisma_id)
    if r is None:
        return None
    return {"id": r["id"], "sinav_id": r["sinav_id"], "durum": r["durum"],
            "olaylar": json.loads(r["olaylar"]),
            "rapor": json.loads(r["rapor"]) if r["rapor"] is not None else None,
            "mesaj": r["mesaj"]}
