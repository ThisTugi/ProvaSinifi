"""Mal: konuyu bilmez; yalnız yüzeysel ipuçlarıyla tahmin eder. Cevabı ele veren soruyu avlar.

Önce kod sezgileri (test-bilgeliği): en uzun şık, kökle kelime örtüşmesi, "hepsi/hiçbiri",
kesin ifadeler ("her zaman", "asla") cezası, diğer şıklarla en çok ortak kelime (yakınsama).
Net bir kazanan varsa LLM çağrılmaz. Yoksa ucuz model, yalnız bu ipuçlarına bakarak seçer.
Rastgele tahmin yok: LLM de başarısız olursa en yüksek puanlı şık seçilir.
"""
from __future__ import annotations

import re
import statistics

from pydantic import BaseModel

from ..llm import LLMHatasi, LLMIstemcisi
from ..modeller import AvciSonucu, Bulgu, Soru, icerik
from .ortak import Yayinci, gecerli_sik, kisalt, yayinla

AD = "Mal"
NET_FARK = 1.0  # en iyi iki şık arasındaki puan farkı bu kadarsa LLM'e gerek yok

KAPSAYICI = re.compile(r"\b(hepsi|tümü|hepsidir|yukarıdakilerin hepsi|all of the above|both)\b", re.I)
HICBIRI = re.compile(r"\b(hiçbiri|none of the above)\b", re.I)
KESIN = re.compile(r"\b(her zaman|asla|hiçbir zaman|kesinlikle|daima|always|never)\b", re.I)
DURAK = {"ve", "ile", "bir", "bu", "şu", "için", "olan", "olarak", "hangisi", "hangisidir",
         "aşağıdakilerden", "değildir", "midir", "nedir", "kaçtır", "gibi", "daha", "en", "the", "of", "and"}


def _kok(kelime: str) -> str:
    # Türkçe ekleri kabaca atmak için ilk 5 harf.
    return kelime[:5]


def _kelimeler(metin: str) -> set[str]:
    kelimeler = re.findall(r"[a-zçğıöşü0-9]+", metin.replace("I", "ı").replace("İ", "i").lower())
    return {_kok(k) for k in kelimeler if len(k) >= 4 and k not in DURAK}


def ipuclari(soru: Soru) -> dict[str, dict]:
    """Her şık için puan ve hangi yüzeysel ipuçlarının tetiklendiği. Saf kod, LLM yok."""
    uzunluklar = {k: len(v) for k, v in soru.siklar.items()}
    medyan = statistics.median(uzunluklar.values())
    kok_kelimeler = _kelimeler(soru.metin)
    sik_kelimeleri = {k: _kelimeler(v) for k, v in soru.siklar.items()}
    sonuc: dict[str, dict] = {}
    for k, v in soru.siklar.items():
        puan, nedenler = 0.0, []
        if uzunluklar[k] == max(uzunluklar.values()) and medyan > 0 and uzunluklar[k] >= 1.4 * medyan:
            puan += 1.5
            nedenler.append("belirgin şekilde en uzun şık")
        ortak = kok_kelimeler & sik_kelimeleri[k]
        if ortak:
            puan += min(len(ortak), 3) * 0.7
            nedenler.append(f"sorudaki kelimeyi tekrarlıyor ({', '.join(sorted(ortak))})")
        if KAPSAYICI.search(v):
            puan += 1.2
            nedenler.append("'hepsi' türü şık")
        if HICBIRI.search(v):
            puan += 0.4
            nedenler.append("'hiçbiri' türü şık")
        if KESIN.search(v):
            puan -= 1.0
            nedenler.append("kesin ifade içeriyor (genelde yanlış olur)")
        digerleri = set().union(*(s for kk, s in sik_kelimeleri.items() if kk != k))
        yakinsama = len(sik_kelimeleri[k] & digerleri)
        if yakinsama >= 2:
            puan += 0.3 * min(yakinsama, 3)
            nedenler.append("diğer şıklarla en çok ortak kelime")
        sonuc[k] = {"puan": round(puan, 2), "nedenler": nedenler}
    return sonuc


class MalCevap(BaseModel):
    cevap: str
    gerekce: str


SISTEM = """Sen Mal'sın: bu dersi hiç bilmeyen ama test çözme hilelerini bilen bir öğrencisin.
Konu bilgini KULLANMA; soruyu çözmeye çalışma. Yalnız şıkların görünüşüne bak: uzunluk,
sorudaki kelimeyi tekrarlaması, "hepsi/hiçbiri", kesin ifadeler, şıkların birbirine benzerliği.
Sana kodun bulduğu ipuçları da veriliyor. En "doğru görünen" şıkkı seç, gerekçe tek cümle ve
yalnız yüzeysel ipucuna dayansın."""


async def mal(soru: Soru, llm: LLMIstemcisi, yayinci: Yayinci = None) -> AvciSonucu:
    ip = ipuclari(soru)
    sirali = sorted(ip.items(), key=lambda x: (-x[1]["puan"], -len(soru.siklar[x[0]])))
    (en_iyi, bilgi), ikinci_puan = sirali[0], (sirali[1][1]["puan"] if len(sirali) > 1 else 0.0)
    yontem = "kod"
    if bilgi["puan"] > 0 and bilgi["puan"] - ikinci_puan >= NET_FARK:
        cevap, gerekce = en_iyi, f"{en_iyi}: {'; '.join(bilgi['nedenler'])}."
    else:
        ozet = "\n".join(f"{k}: puan {v['puan']}, ipuçları: {', '.join(v['nedenler']) or 'yok'}" for k, v in ip.items())
        try:
            c = await llm.json_cagir(SISTEM, icerik(f"{soru.ogrenci_metni()}\n\nKodun bulduğu ipuçları:\n{ozet}", [soru]),
                                     MalCevap, sinif="ucuz", sicaklik=0.3)
            cevap, gerekce, yontem = gecerli_sik(c.cevap, soru.siklar), c.gerekce, "llm"
        except LLMHatasi:
            cevap = None
        if cevap is None:
            cevap, yontem = en_iyi, "kod-yedek"
            gerekce = f"{en_iyi}: {'; '.join(bilgi['nedenler']) or 'en yüksek yüzeysel puan'}."

    bulgular = []
    if cevap == soru.anahtar:
        neden = "; ".join(ip[cevap]["nedenler"]) or kisalt(gerekce)
        bulgular.append(Bulgu(kim=AD, sebep="ipucu_veriyor",
                              aciklama=f"Konuyu bilmeyen Mal doğru buldu ({neden})."))
    await yayinla(yayinci, {"tip": "ogrenci_cevapladi", "ogrenci": AD, "soru": soru.id,
                            "cevap": cevap, "gerekce": kisalt(gerekce)})
    return AvciSonucu(kim=AD, soru=soru.id, cevap=cevap, gerekce=gerekce, bulgular=bulgular,
                      ek={"ipuclari": ip, "yontem": yontem})
