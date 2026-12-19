"""Gerçek sağlayıcıya küçük bir duman testi: 3 çağrı (düz, JSON + şema, araç çağrısı).

Çalıştırma (backend/ içinden):
    python -m scripts.llm_deneme              # .env'deki modellerle 3 çağrı
    python -m scripts.llm_deneme --modeller   # anahtarın eriştiği modeller + görsel okuyabilen hangisi
    python -m scripts.llm_deneme --modeller --aday glm-4.7,glm-4.5v
Anahtar .env'den okunur, hiçbir yere yazdırılmaz.
--modeller maliyeti: aday başına 1 kısa metin + 1 küçük görsel çağrısı.
"""
import argparse
import asyncio
import base64
import json
import random
import struct
import sys
import time
import zlib

from pydantic import BaseModel

from app.config import ayarlar
from app.llm import LLMHatasi, LLMIstemcisi


class Cevap(BaseModel):
    cevap: str
    gerekce: str


SORU = "Soru: 2x + 3 = 11 ise x kaçtır?\nA) 3  B) 4  C) 5  D) 7"

ARAC = [{
    "type": "function",
    "function": {
        "name": "hesapla",
        "description": "Matematik ifadesini hesaplar.",
        "parameters": {"type": "object", "properties": {"ifade": {"type": "string"}}, "required": ["ifade"]},
    },
}]


async def adim(ad: str, is_):
    t = time.perf_counter()
    try:
        sonuc = await is_
        print(f"[OK]   {ad} ({time.perf_counter() - t:.1f} sn): {sonuc}")
        return True
    except LLMHatasi as e:
        print(f"[HATA] {ad} ({time.perf_counter() - t:.1f} sn): {e}")
        return False


# /models listesi gelmezse yoklanacak adaylar (Z.ai belgelerinde geçen adlar; doğruluğu yoklamayla anlaşılır).
ADAYLAR = ["glm-5.1", "glm-5", "glm-5-turbo", "glm-4.7", "glm-4.6", "glm-4.5", "glm-4.5-air",
           "glm-4.6v", "glm-4.5v"]
RENKLER = {"kırmızı": (220, 30, 30), "yeşil": (30, 170, 60), "mavi": (30, 70, 220),
           "sarı": (240, 210, 20), "siyah": (0, 0, 0), "mor": (130, 40, 170)}
RENK_ES = {"kırmızı": ("kırmızı", "red"), "yeşil": ("yeşil", "green"), "mavi": ("mavi", "blue"),
           "sarı": ("sarı", "yellow"), "siyah": ("siyah", "black"), "mor": ("mor", "purple", "violet")}


def tek_renk_png(rgb: tuple[int, int, int], boyut: int = 32) -> bytes:
    """Kütüphanesiz düz renkli PNG (görsel okuma testi için)."""
    satir = b"\x00" + bytes(rgb) * boyut
    def parca(tur: bytes, veri: bytes) -> bytes:
        return struct.pack(">I", len(veri)) + tur + veri + struct.pack(">I", zlib.crc32(tur + veri) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", boyut, boyut, 8, 2, 0, 0, 0)
    imza = bytes([0x89]) + b"PNG" + bytes([13, 10, 26, 10])
    return (imza + parca(b"IHDR", ihdr) + parca(b"IDAT", zlib.compress(satir * boyut))
            + parca(b"IEND", b""))


async def model_yokla(c: LLMIstemcisi, model: str) -> dict:
    sonuc = {"model": model, "erisim": False, "gorsel": None, "not": ""}
    try:
        await c.sohbet([{"role": "user", "content": "Yalnız 'tamam' yaz."}], model=model, en_cok_token=200)
        sonuc["erisim"] = True
    except LLMHatasi as e:
        sonuc["not"] = str(e)[:90]
        return sonuc
    renk = random.choice(list(RENKLER))
    url = "data:image/png;base64," + base64.b64encode(tek_renk_png(RENKLER[renk])).decode()
    try:
        m = await c.sohbet([{"role": "user", "content": [
            {"type": "text", "text": "Bu görselin rengi ne? Tek kelimeyle Türkçe cevap ver."},
            {"type": "image_url", "image_url": {"url": url}}]}], model=model, en_cok_token=300)
        cevap = (m.get("content") or "").lower()
        sonuc["gorsel"] = any(k in cevap for k in RENK_ES[renk])
        sonuc["not"] = f"görsel {renk}, cevap: {cevap.strip()[:30]!r}"
    except LLMHatasi as e:
        sonuc["gorsel"] = False
        sonuc["not"] = f"görsel kabul edilmedi: {str(e)[:60]}"
    return sonuc


async def modelleri_yokla(c: LLMIstemcisi, adaylar: list[str] | None) -> list[dict]:
    liste = await c.modelleri_listele()
    if adaylar:
        hedef = adaylar
        print(f"Elle verilen adaylar: {', '.join(hedef)}")
    elif liste:
        hedef = liste
        print(f"/models listesi ({len(liste)}): {', '.join(liste)}")
    else:
        hedef = ADAYLAR
        print("/models listesi alınamadı; bilinen adaylar yoklanıyor.")
    sonuclar = list(await asyncio.gather(*[model_yokla(c, m) for m in hedef]))
    print()
    print(f"{'model':<16} {'erişim':<7} {'görsel':<7} not")
    for s in sonuclar:
        gorsel = {True: "EVET", False: "hayır", None: "-"}[s["gorsel"]]
        print(f"{s['model']:<16} {'EVET' if s['erisim'] else 'yok':<7} {gorsel:<7} {s['not']}")
    return sonuclar


async def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Gerçek LLM sağlayıcısı duman testi")
    p.add_argument("--modeller", action="store_true", help="Erişilen modelleri ve görsel desteğini yokla")
    p.add_argument("--aday", help="Virgülle ayrılmış model adları (yoklama için)")
    arg = p.parse_args(argv)
    a = ayarlar()
    print(f"base_url={a.llm_base_url}  guclu={a.llm_model_guclu or '-'}  ucuz={a.llm_model_ucuz or '(guclu)'}"
          f"  json_modu={a.llm_json_modu}  anahtar={'var' if a.llm_api_key.get_secret_value() else 'YOK'}"
          f"  ucuz_saglayici={a.llm_ucuz_base_url if a.llm_ucuz_ayri else '(ana)'}")
    if arg.modeller:
        if not (a.llm_api_key.get_secret_value() and a.llm_base_url):
            print("LLM_API_KEY ve LLM_BASE_URL .env'de dolu olmalı (varsayılan adres yok).")
            return 2
        # Yoklamada model adı her çağrıda verilir; LLM_MODEL_GUCLU boşsa yer tutucu yeter.
        a = a.model_copy(update={"llm_model_guclu": a.llm_model_guclu or "yoklama"})
        c = LLMIstemcisi(a, en_cok_deneme=2)
        try:
            sonuclar = await modelleri_yokla(c, [x.strip() for x in arg.aday.split(",")] if arg.aday else None)
        finally:
            await c.kapat()
        return 0 if any(s["erisim"] for s in sonuclar) else 1
    if not a.llm_ayarli:
        print("LLM_API_KEY, LLM_BASE_URL ve LLM_MODEL_GUCLU .env'de dolu olmalı.")
        return 2
    c = LLMIstemcisi(a)
    try:
        async def duz():
            m = await c.sohbet([{"role": "user", "content": "Yalnız 'merhaba' yaz."}], sinif="ucuz", en_cok_token=20)
            return repr(m.get("content"))

        async def jsn():
            r = await c.json_cagir("Sen bir öğrencisin. Soruyu çöz.", SORU, Cevap, sinif="ucuz")
            return r.model_dump()

        async def arac():
            m = await c.sohbet(
                [{"role": "system", "content": "Hesabı mutlaka hesapla aracıyla yap."},
                 {"role": "user", "content": "(11-3)/2 kaç? Aracı kullan."}],
                sinif="guclu", araclar=ARAC)
            cagrilar = m.get("tool_calls") or []
            if not cagrilar:
                raise LLMHatasi(f"Araç çağrılmadı; içerik: {m.get('content')!r}")
            f = cagrilar[0]["function"]
            return f"{f['name']}({json.loads(f['arguments'])})"

        sonuclar = [
            await adim("düz çağrı", duz()),
            await adim("JSON + şema", jsn()),
            await adim("araç çağrısı (güçlü)", arac()),
        ]
    finally:
        await c.kapat()
    return 0 if all(sonuclar) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
