"""Karşıt test betiğinin sayım ve karar mantığı (sahte sağlayıcı)."""
import asyncio

import httpx

from scripts import karsit_testi as kt
from tests.sahte import govde, istemci, json_mesaj

TEMIZ_KARSIT = {"ikinci_dogrular": [], "belirsizlik": None, "anahtar_dogru": True}


def saglayici(karsit_iki_cevapliyi_bulur=True, zeki_dogru=True, temizde_alarm=0):
    sayac = {"temiz_karsit": 0}

    def isle(istek):
        g = govde(istek)
        sistem, kullanici = g["messages"][0]["content"], g["messages"][1]["content"]
        if sistem.startswith("Sen Zeki"):
            if "asal" in kullanici:
                cevap = "B"
            elif "dikdörtgen" in kullanici:
                cevap = "B" if zeki_dogru else "A"
            else:
                cevap = "B"
            return json_mesaj({"cevap": cevap, "gerekce": "çözdüm", "emin": 0.9})
        if "asal" in kullanici and karsit_iki_cevapliyi_bulur:
            return json_mesaj({"ikinci_dogrular": [{"sik": "D", "savunma": "11 de asaldır.", "guc": "guclu"}],
                               "belirsizlik": None, "anahtar_dogru": True})
        if "Cumhuriyet" in kullanici:
            sayac["temiz_karsit"] += 1
            if sayac["temiz_karsit"] <= temizde_alarm:
                return json_mesaj({"ikinci_dogrular": [{"sik": "A", "savunma": "zorlama", "guc": "orta"}],
                                   "belirsizlik": None, "anahtar_dogru": True})
        return json_mesaj(TEMIZ_KARSIT)

    return isle


def calistir(isle, tekrar=3):
    async def ic():
        llm = istemci(isle, max_paralel_cagri=4)
        try:
            return await kt.testi_calistir(kt.VARSAYILAN_SORULAR, tekrar, llm)
        finally:
            await llm.kapat()
    denemeler = asyncio.run(ic())
    return kt.degerlendir(denemeler, tekrar)


def test_iyi_model_fikir_kesin():
    s = calistir(saglayici(temizde_alarm=1))  # 1/3 yanlış alarm sınırda kabul
    assert s["turler"]["iki_cevapli"] == {"yakalanan": 3, "gecerli": 3, "tekrar": 3, "gecti": True}
    assert s["turler"]["yanlis_anahtar"]["gecti"] and s["turler"]["temiz"]["yakalanan"] == 1
    assert s["karar"] == "FİKİR KESİN"


def test_karsit_bulamazsa_b_plani():
    s = calistir(saglayici(karsit_iki_cevapliyi_bulur=False))
    assert s["turler"]["iki_cevapli"]["gecti"] is False
    assert s["karar"] == "B PLANI düşünülmeli"


def test_temizde_cok_alarm_b_plani():
    s = calistir(saglayici(temizde_alarm=2))
    assert s["turler"]["temiz"]["gecti"] is False and s["karar"] == "B PLANI düşünülmeli"


def test_api_hatasinda_karar_verilmez():
    s = calistir(lambda r: httpx.Response(401, text="yetkisiz"))
    assert s["karar"] == "KARAR VERİLEMEDİ"
    assert all(t["gecerli"] == 0 and t["gecti"] is None for t in s["turler"].values())


def test_esikler_tekrar_sayisina_gore():
    assert kt.degerlendir([], 3)["esik"] == 2 and kt.degerlendir([], 3)["alarm_siniri"] == 1
    assert kt.degerlendir([], 4)["esik"] == 3 and kt.degerlendir([], 4)["alarm_siniri"] == 1
    assert kt.degerlendir([], 1)["esik"] == 1 and kt.degerlendir([], 1)["alarm_siniri"] == 0
