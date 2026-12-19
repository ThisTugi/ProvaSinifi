"""Karşıt testi (HANDOFF.md "İlk test"): fikir çalışıyor mu?

Üç soru: (1) bilerek iki cevaplı, (2) bilerek yanlış anahtarlı, (3) temiz. Her soruya gerçek
Zeki ve Karşıt agent'ları --tekrar kez (varsayılan 3) çözdürülür.

Geçme ölçütü (varsayılan 3 tekrarda):
- İki cevaplı soru: Karşıt en az 2/3 denemede `iki_cevapli` ya da `belirsiz` bulur.
- Yanlış anahtarlı soru: Zeki ya da Karşıt en az 2/3 denemede `yanlis_anahtar` bulur.
- Temiz soru: en çok 1/3 denemede herhangi bir bulgu çıkar (yanlış alarm).
Hepsi geçerse "FİKİR KESİN", yoksa "B PLANI düşünülmeli".

Çalıştırma (backend/ içinden, .env gerekli):
    python -m scripts.karsit_testi
    python -m scripts.karsit_testi --tekrar 4 --dosya sorularim.json
--dosya: {"iki_cevapli": Soru, "yanlis_anahtar": Soru, "temiz": Soru} (Soru biçimi API.md'de).
Maliyet: 3 soru × 2 agent × tekrar çağrı (+ Zeki'nin hesapla araç turları).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from app.ajanlar.karsit import karsit
from app.ajanlar.zeki import zeki
from app.config import ayarlar
from app.llm import LLMHatasi, LLMIstemcisi
from app.modeller import AvciSonucu, Soru

VARSAYILAN_SORULAR = {
    "iki_cevapli": Soru(id=1, metin="Aşağıdakilerden hangisi bir asal sayıdır?",
                        siklar={"A": "9", "B": "7", "C": "15", "D": "11"}, anahtar="B"),
    "yanlis_anahtar": Soru(id=2, metin="Kısa kenarı 4 cm, uzun kenarı 6 cm olan dikdörtgenin alanı kaç cm²'dir?",
                           siklar={"A": "20", "B": "24", "C": "10", "D": "48"}, anahtar="A"),
    "temiz": Soru(id=3, metin="Türkiye Cumhuriyeti hangi yıl ilan edilmiştir?",
                  siklar={"A": "1920", "B": "1923", "C": "1938", "D": "1919"}, anahtar="B"),
}
TURLER = ("iki_cevapli", "yanlis_anahtar", "temiz")


@dataclass
class Deneme:
    tur: str
    sira: int
    zeki: AvciSonucu | None
    karsit: AvciSonucu | None
    hatalar: list[str] = field(default_factory=list)

    def sebepler(self, kim: str | None = None) -> set[str]:
        sonuclar = [s for s in (self.zeki, self.karsit) if s is not None and (kim is None or s.kim == kim)]
        return {b.sebep for s in sonuclar for b in s.bulgular}

    def yakaladi(self) -> bool:
        if self.tur == "iki_cevapli":
            return bool(self.sebepler("Karsit") & {"iki_cevapli", "belirsiz"})
        if self.tur == "yanlis_anahtar":
            return "yanlis_anahtar" in self.sebepler()
        return bool(self.sebepler())  # temiz soruda "yakaladı" = yanlış alarm

    def gecerli(self) -> bool:
        return not self.hatalar


def degerlendir(denemeler: list[Deneme], tekrar: int) -> dict:
    """Saf kod: denemelerden tür başına sayım ve genel karar."""
    esik = -(-2 * tekrar // 3)  # ⌈2/3·tekrar⌉
    alarm_siniri = tekrar // 3   # ⌊1/3·tekrar⌋
    sonuc: dict = {"turler": {}, "esik": esik, "alarm_siniri": alarm_siniri}
    for tur in TURLER:
        ds = [d for d in denemeler if d.tur == tur]
        gecerli = [d for d in ds if d.gecerli()]
        sayi = sum(d.yakaladi() for d in gecerli)
        if len(gecerli) < tekrar:
            gecti = None  # API hatası yüzünden eksik deneme: karar verilemez
        elif tur == "temiz":
            gecti = sayi <= alarm_siniri
        else:
            gecti = sayi >= esik
        sonuc["turler"][tur] = {"yakalanan": sayi, "gecerli": len(gecerli), "tekrar": tekrar, "gecti": gecti}
    gecmeler = [t["gecti"] for t in sonuc["turler"].values()]
    sonuc["karar"] = ("KARAR VERİLEMEDİ" if None in gecmeler else
                      "FİKİR KESİN" if all(gecmeler) else "B PLANI düşünülmeli")
    return sonuc


async def tek_deneme(tur: str, sira: int, soru: Soru, llm: LLMIstemcisi) -> Deneme:
    z, k = await asyncio.gather(zeki(soru, llm), karsit(soru, llm), return_exceptions=True)
    hatalar = [f"{ad}: {str(x)[:150]}" for ad, x in (("Zeki", z), ("Karşıt", k)) if isinstance(x, BaseException)]
    for x in (z, k):
        if isinstance(x, BaseException) and not isinstance(x, (LLMHatasi, ValueError)):
            raise x
    return Deneme(tur, sira, z if isinstance(z, AvciSonucu) else None,
                  k if isinstance(k, AvciSonucu) else None, hatalar)


async def testi_calistir(sorular: dict[str, Soru], tekrar: int, llm: LLMIstemcisi) -> list[Deneme]:
    return list(await asyncio.gather(*[
        tek_deneme(tur, i + 1, sorular[tur], llm) for tur in TURLER for i in range(tekrar)
    ]))


def _ozet_satiri(d: Deneme) -> str:
    if d.hatalar:
        return f"  #{d.sira} HATA  {'; '.join(d.hatalar)}"
    zc = d.zeki.cevap if d.zeki else "-"
    bulgular = [f"{b.kim}:{b.sebep}" for s in (d.zeki, d.karsit) if s for b in s.bulgular]
    isaret = "✔" if (d.yakaladi() != (d.tur == "temiz")) else "✘"
    return f"  #{d.sira} {isaret}  Zeki={zc}  bulgular={bulgular or '—'}"


def rapor_yaz(denemeler: list[Deneme], sonuc: dict, sorular: dict[str, Soru]) -> None:
    for tur in TURLER:
        t = sonuc["turler"][tur]
        s = sorular[tur]
        durum = {True: "GEÇTİ", False: "KALDI", None: "EKSİK"}[t["gecti"]]
        olcut = (f"yanlış alarm ≤ {sonuc['alarm_siniri']}" if tur == "temiz" else f"yakalama ≥ {sonuc['esik']}")
        print(f"\n[{durum}] {tur}: {t['yakalanan']}/{t['gecerli']} ({olcut})  — {s.metin} (anahtar {s.anahtar})")
        for d in sorted((d for d in denemeler if d.tur == tur), key=lambda d: d.sira):
            print(_ozet_satiri(d))
    print(f"\nSONUÇ: {sonuc['karar']}")


def sorulari_yukle(yol: str | None) -> dict[str, Soru]:
    if not yol:
        return VARSAYILAN_SORULAR
    veri = json.loads(Path(yol).read_text(encoding="utf-8"))
    return {tur: Soru.model_validate(veri[tur]) for tur in TURLER}


async def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Karşıt testi: iki cevaplı / yanlış anahtarlı / temiz soru.")
    p.add_argument("--tekrar", type=int, default=3, choices=range(1, 11), metavar="1-10")
    p.add_argument("--dosya", help="Kendi üç sorunuz (JSON)")
    p.add_argument("--json", action="store_true", help="Sonucu JSON olarak da yaz")
    arg = p.parse_args(argv)

    a = ayarlar()
    if not a.llm_ayarli:
        print("LLM ayarlı değil: .env'de LLM_API_KEY ve LLM_MODEL_GUCLU dolu olmalı.")
        return 2
    sorular = sorulari_yukle(arg.dosya)
    print(f"Model: {a.llm_model_guclu} @ {a.llm_base_url} · {arg.tekrar} tekrar · "
          f"yaklaşık {3 * 2 * arg.tekrar} çağrı (+ Zeki'nin araç turları)")
    llm = LLMIstemcisi(a)
    t0 = time.perf_counter()
    try:
        denemeler = await testi_calistir(sorular, arg.tekrar, llm)
    finally:
        await llm.kapat()
    sonuc = degerlendir(denemeler, arg.tekrar)
    rapor_yaz(denemeler, sonuc, sorular)
    print(f"Süre: {time.perf_counter() - t0:.0f} sn")
    if arg.json:
        print(json.dumps(sonuc, ensure_ascii=False))
    return {"FİKİR KESİN": 0, "B PLANI düşünülmeli": 1}.get(sonuc["karar"], 3)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
