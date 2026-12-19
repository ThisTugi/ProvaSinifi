"""Karşıt: soruyu çözmez; anahtar dışında savunulabilir ikinci bir şık ya da belirsizlik arar."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from ..llm import LLMIstemcisi
from ..modeller import AvciSonucu, Bulgu, Soru, icerik
from .ortak import Yayinci, gecerli_sik, kisalt, yayinla

AD = "Karsit"

SISTEM = """Sen Karşıt'sın: itirazcı, konuyu iyi bilen bir öğrencisin. Soruyu çözmüyorsun;
hocanın anahtarını biliyorsun ve onu çürütmeye çalışıyorsun. Görevin:
1) Anahtar DIŞINDAKİ her şık için: bilgili bir öğrenci bu şıkkın da doğru olduğunu ders kitabına
   dayanarak savunabilir mi? Gerçekten savunulabilenleri yaz. Zorlama savunma yazma; şık açıkça
   yanlışsa listeye koyma. guc: "guclu" (itiraz kabul edilir), "orta" (tartışmalı), "zayif".
2) Soru kökü birden fazla şekilde okunabiliyor mu, eksik bilgi/koşul var mı? Varsa "belirsizlik"e yaz, yoksa null.
3) Anahtarın kendisi savunulabilir mi? Açıkça yanlışsa anahtar_dogru=false.
Abartma: sağlam bir soruda listeyi boş bırakmak doğru cevaptır."""


class Savunma(BaseModel):
    sik: str
    savunma: str
    guc: Literal["guclu", "orta", "zayif"]


class KarsitCevap(BaseModel):
    ikinci_dogrular: list[Savunma]
    belirsizlik: str | None = None
    anahtar_dogru: bool = True
    anahtar_yorumu: str | None = None


async def karsit(soru: Soru, llm: LLMIstemcisi, yayinci: Yayinci = None) -> AvciSonucu:
    kullanici = icerik(f"{soru.ogrenci_metni()}\n\nHocanın anahtarı: {soru.anahtar}", [soru])
    c = await llm.json_cagir(SISTEM, kullanici, KarsitCevap, sinif="guclu", sicaklik=0.3)

    bulgular: list[Bulgu] = []
    ciddi = []
    for s in c.ikinci_dogrular:
        sik = gecerli_sik(s.sik, soru.siklar)
        if sik and sik != soru.anahtar and s.guc in ("guclu", "orta"):
            ciddi.append((sik, s))
    for sik, s in ciddi:
        bulgular.append(Bulgu(kim=AD, sebep="iki_cevapli",
                              aciklama=f"{sik} şıkkı da savunulabilir ({s.guc}): {kisalt(s.savunma)}"))
    if c.belirsizlik and c.belirsizlik.strip():
        bulgular.append(Bulgu(kim=AD, sebep="belirsiz", aciklama=kisalt(c.belirsizlik)))
    if not c.anahtar_dogru:
        bulgular.append(Bulgu(kim=AD, sebep="yanlis_anahtar",
                              aciklama=kisalt(c.anahtar_yorumu or f"Karşıt {soru.anahtar} anahtarını savunulamaz buldu.")))

    # Arayüz için "cevap": en güçlü itiraz edilen şık; itiraz yoksa anahtarı kabul etmiştir.
    ciddi.sort(key=lambda x: x[1].guc != "guclu")
    cevap = ciddi[0][0] if ciddi else soru.anahtar
    gerekce = kisalt(ciddi[0][1].savunma) if ciddi else (kisalt(c.belirsizlik) if c.belirsizlik else "İtirazım yok, anahtar tek doğru.")
    await yayinla(yayinci, {"tip": "ogrenci_cevapladi", "ogrenci": AD, "soru": soru.id,
                            "cevap": cevap, "gerekce": gerekce})
    return AvciSonucu(kim=AD, soru=soru.id, cevap=cevap, gerekce=gerekce, bulgular=bulgular,
                      ek=c.model_dump())
