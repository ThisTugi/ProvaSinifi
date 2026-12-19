"""Gerçek sağlayıcıya küçük bir duman testi: 3 çağrı (düz, JSON + şema, araç çağrısı).

Çalıştırma (backend/ içinden):  python -m scripts.llm_deneme
Anahtar .env'den okunur, hiçbir yere yazdırılmaz. Maliyet: 3 kısa çağrı.
"""
import asyncio
import json
import sys
import time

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


async def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = ayarlar()
    print(f"base_url={a.llm_base_url}  guclu={a.llm_model_guclu or '-'}  ucuz={a.llm_model_ucuz or '(guclu)'}"
          f"  json_modu={a.llm_json_modu}  anahtar={'var' if a.llm_api_key.get_secret_value() else 'YOK'}")
    if not a.llm_ayarli:
        print("LLM_API_KEY ve LLM_MODEL_GUCLU .env'de dolu olmalı.")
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
