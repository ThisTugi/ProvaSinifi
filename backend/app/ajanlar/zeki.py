"""Zeki: soruyu çözer, hesapları `hesapla` aracıyla doğrular. Yanlış cevap anahtarını avlar."""
from __future__ import annotations

import json

from pydantic import BaseModel, Field, ValidationError

from ..hesapla import HESAPLA_ARACI, HesapHatasi, hesapla
from ..llm import LLMHatasi, LLMIstemcisi, _json_ayikla
from ..modeller import AvciSonucu, Bulgu, Soru
from ..modeller import icerik as mesaj_icerigi
from .ortak import Yayinci, gecerli_sik, kisalt, yayinla

AD = "Zeki"
EN_COK_ADIM = 5

SISTEM = """Sen Zeki'sin: konuya çok hakim, titiz bir öğrencisin. Görevin çoktan seçmeli soruyu
gerçekten çözmek. Sayısal ya da cebirsel her adımı kafadan değil `hesapla` aracıyla doğrula.
Cevap anahtarını görmüyorsun; kendi çözümüne güven.
Bitirince yalnız şu JSON'u yaz: {"cevap": "<şık harfi>", "gerekce": "<en çok 2 cümle>", "emin": <0-1 arası sayı>}"""


class ZekiCevap(BaseModel):
    cevap: str
    gerekce: str
    emin: float = Field(ge=0, le=1)


def _arac_calistir(arguman_metni: str) -> str:
    try:
        ifade = json.loads(arguman_metni or "{}").get("ifade", "")
        return hesapla(ifade)
    except (json.JSONDecodeError, AttributeError):
        return "HATA: argüman {\"ifade\": \"...\"} biçiminde olmalı"
    except HesapHatasi as e:
        return f"HATA: {e}"


async def zeki(soru: Soru, llm: LLMIstemcisi, yayinci: Yayinci = None) -> AvciSonucu:
    mesajlar: list[dict] = [
        {"role": "system", "content": SISTEM},
        {"role": "user", "content": mesaj_icerigi(soru.ogrenci_metni(), [soru])},
    ]
    hesaplar: list[dict] = []
    duzeltme_istendi = False
    sonuc: ZekiCevap | None = None
    # Araç tanımı her adımda gönderilir: geçmişte araç çağrısı varken araçsız istek bazı sağlayıcılarda
    # (Groq) model yine araç çağırınca HTTP 400 veriyor. Sınıra gelince araç yerine cevap istenir.
    for adim in range(EN_COK_ADIM + 1):
        m = await llm.sohbet(mesajlar, sinif="guclu", araclar=[HESAPLA_ARACI], sicaklik=0.2)
        cagrilar = m.get("tool_calls") or []
        if cagrilar:
            if adim >= EN_COK_ADIM:
                break
            mesajlar.append({"role": "assistant", "content": m.get("content"), "tool_calls": cagrilar})
            for c in cagrilar:
                cikti = _arac_calistir(c.get("function", {}).get("arguments", ""))
                hesaplar.append({"ifade": c.get("function", {}).get("arguments", ""), "sonuc": cikti})
                mesajlar.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": cikti})
            if adim == EN_COK_ADIM - 1:
                mesajlar.append({"role": "user", "content": "Hesap hakkın bitti; araç kullanmadan yalnız JSON cevabını yaz."})
            continue
        icerik = m.get("content") or ""
        try:
            sonuc = ZekiCevap.model_validate(_json_ayikla(icerik))
            break
        except (ValueError, ValidationError) as e:
            if duzeltme_istendi:
                raise LLMHatasi(f"Zeki geçerli JSON vermedi: {kisalt(str(e), 200)}") from e
            duzeltme_istendi = True
            mesajlar += [{"role": "assistant", "content": icerik},
                         {"role": "user", "content": "Yalnız istenen JSON'u yaz: {\"cevap\", \"gerekce\", \"emin\"}."}]
    if sonuc is None:
        raise LLMHatasi("Zeki adım sınırında bitiremedi")

    cevap = gecerli_sik(sonuc.cevap, soru.siklar)
    bulgular = []
    if cevap is not None and cevap != soru.anahtar:
        bulgular.append(Bulgu(
            kim=AD, sebep="yanlis_anahtar",
            aciklama=f"Zeki {cevap} buldu (eminlik {sonuc.emin:.0%}), anahtar {soru.anahtar}. {kisalt(sonuc.gerekce)}",
        ))
    await yayinla(yayinci, {"tip": "ogrenci_cevapladi", "ogrenci": AD, "soru": soru.id,
                            "cevap": cevap, "gerekce": kisalt(sonuc.gerekce)})
    return AvciSonucu(kim=AD, soru=soru.id, cevap=cevap, gerekce=sonuc.gerekce, bulgular=bulgular,
                      ek={"emin": sonuc.emin, "hesaplar": hesaplar})
