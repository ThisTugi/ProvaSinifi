"""Bilgi durumu: hangi soruyu bilip bilmediğine kod karar verir (sabit tohumlu, seviyeye göre oranlı)."""
import asyncio
from collections import Counter

from app.ajanlar.sinif import BILGI_ORANLARI, bilgi_durumu, ogrenci_coz
from app.modeller import Soru
from tests.sahte import govde, istemci, json_mesaj

SORULAR = [Soru(id=i, metin=f"Soru {i}", siklar=dict(zip("ABCD", "1234")), anahtar="A") for i in range(1, 301)]


def test_sabit_tohumlu():
    assert [bilgi_durumu(3, "orta", s) for s in SORULAR] == [bilgi_durumu(3, "orta", s) for s in SORULAR]
    # Düzeltilen soru (aynı id, farklı metin) aynı öğrenciye aynı durumla gider.
    duz = SORULAR[4].model_copy(update={"metin": "düzeltilmiş"})
    assert bilgi_durumu(3, "orta", duz) == bilgi_durumu(3, "orta", SORULAR[4])


def test_oranlar_seviyeye_uyar():
    for seviye, (biliyor, kismen, bilmiyor) in BILGI_ORANLARI.items():
        c = Counter(bilgi_durumu(sira, seviye, s) for sira in range(10) for s in SORULAR)
        n = sum(c.values())
        assert abs(c["biliyor"] / n - biliyor) < 0.03
        assert abs(c["kismen"] / n - kismen) < 0.03
        assert abs((c["bilmiyor"] + c["sansli"]) / n - bilmiyor) < 0.03
    assert Counter(bilgi_durumu(0, "guclu", s) for s in SORULAR)["bilmiyor"] == 0


def test_durum_ogrenci_mesajina_yazilir():
    gonderilen = []

    def isleyici(istek):
        gonderilen.append(govde(istek))
        return json_mesaj({"cevaplar": [{"soru": s.id, "cevap": "A"} for s in SORULAR[:5]]})

    asyncio.run(ogrenci_coz("Ogrenci-1", "zayif", 9, SORULAR[:5], istemci(isleyici)))
    kullanici = gonderilen[0]["messages"][-1]["content"]
    assert kullanici.count("[Durumun:") == 5
    for s in SORULAR[:5]:
        assert {"biliyor": "biliyorsun", "kismen": "KISMEN", "bilmiyor": "BİLMİYORSUN",
                "sansli": "tahminin tutuyor"}[bilgi_durumu(9, "zayif", s)] in kullanici.split(f"Soru {s.id}:")[1]
