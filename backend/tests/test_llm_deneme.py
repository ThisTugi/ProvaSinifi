"""Model yoklama (--modeller): erişim ve görsel testi, sahte sağlayıcı."""
import asyncio
import struct
import zlib

import httpx

from scripts import llm_deneme as ld
from tests.sahte import govde, istemci, mesaj


def test_png_gecerli():
    b = ld.tek_renk_png((220, 30, 30), boyut=4)
    assert b[:8] == bytes([0x89]) + b"PNG" + bytes([13, 10, 26, 10])
    uzunluk = struct.unpack(">I", b[8:12])[0]
    assert b[12:16] == b"IHDR" and uzunluk == 13
    assert zlib.crc32(b[12:16 + uzunluk]) & 0xFFFFFFFF == struct.unpack(">I", b[16 + uzunluk:20 + uzunluk])[0]


def test_yoklama_erisim_ve_gorsel():
    renk = {}

    def isle(istek):
        if istek.url.path.endswith("/models"):
            return httpx.Response(404)
        g = govde(istek)
        icerik = g["messages"][0]["content"]
        if g["model"] == "yok-model":
            return httpx.Response(400, text='{"error": "model not found"}')
        if isinstance(icerik, list):  # görsel çağrısı
            if g["model"] == "metin-model":
                return httpx.Response(400, text="image not supported")
            return mesaj(renk["ad"])
        return mesaj("tamam")

    async def calis():
        c = istemci(isle)
        try:
            ld.random.seed(1)
            renk["ad"] = ld.random.choice(list(ld.RENKLER))
            ld.random.seed(1)
            return await ld.modelleri_yokla(c, ["gorsel-model", "metin-model", "yok-model"])
        finally:
            await c.kapat()

    s = {x["model"]: x for x in asyncio.run(calis())}
    assert s["gorsel-model"]["erisim"] and s["gorsel-model"]["gorsel"] is True
    assert s["metin-model"]["erisim"] and s["metin-model"]["gorsel"] is False
    assert not s["yok-model"]["erisim"] and s["yok-model"]["gorsel"] is None
